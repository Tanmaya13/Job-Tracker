import io
import json
import os
import re
import zipfile
from datetime import timedelta
from urllib.parse import unquote

import pytest
from allauth.account.models import EmailAddress
from allauth.core import context
from allauth.core.exceptions import SignupClosedException
from allauth.socialaccount.internal.flows.login import complete_login
from allauth.socialaccount.models import SocialAccount, SocialLogin
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.contrib.messages.storage.fallback import FallbackStorage
from django.contrib.sessions.middleware import SessionMiddleware
from django.core import mail
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management import call_command
from django.test import RequestFactory, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.adapters import InviteOnlySocialAccountAdapter
from accounts.models import Invite
from accounts.services import is_invited, make_staff_if_admin
from applications.models import Application, Contact, Interview, Offer, Reminder, Resume
from applications.services.export import build_user_export
from applications.tests.factories import make_app, make_user
from jobtracker.constants import INVITE_ONLY_MESSAGE, INVITE_USED_MESSAGE

User = get_user_model()
SIGNUP_URL = "/_allauth/browser/v1/auth/signup"
LOGIN_URL = "/_allauth/browser/v1/auth/login"
VERIFY_URL = "/_allauth/browser/v1/auth/email/verify"
PASSWORD = "a-Long-pass-123"


def signup(email):
    return APIClient().post(SIGNUP_URL, {"email": email, "password": PASSWORD}, format="json")


def make_staff(email="staff@example.com"):
    user = make_user(email)
    user.is_staff = True
    user.save()
    return user


def client_for(user):
    """A client with a real session cookie, so every request goes through the auth middleware."""
    client = APIClient()
    client.force_login(user)
    return client


# --- Invite-only sign-up -------------------------------------------------------------------

@pytest.mark.django_db
def test_email_signup_refused_when_not_invited():
    response = signup("stranger@example.com")
    assert response.status_code == 400
    assert INVITE_ONLY_MESSAGE in json.dumps(response.json())
    assert not User.objects.filter(email__iexact="stranger@example.com").exists()


@pytest.mark.django_db
def test_email_signup_allowed_for_invited_email_with_different_case_and_spaces():
    staff = make_staff()
    response = client_for(staff).post("/api/v1/invite", {"email": " Friend@Example.com "}, format="json")
    assert response.status_code == 201
    assert Invite.objects.get().email == "friend@example.com"
    assert is_invited("  FRIEND@example.COM ")

    response = signup("friend@example.com")
    # 401 = signed up, waiting for email verification (mandatory).
    assert response.status_code == 401
    assert User.objects.filter(email="friend@example.com").exists()

    response = signup("Other.Friend@Example.com")
    assert response.status_code == 400  # a different, uninvited address is still refused


@pytest.mark.django_db
def test_signup_with_an_existing_email_does_not_crash():
    # allauth answers "account already exists" by mail; that mail needs the reset-password frontend URL.
    Invite.objects.create(email="friend@example.com")
    assert signup("friend@example.com").status_code == 401
    mail.outbox.clear()
    response = signup("friend@example.com")
    assert response.status_code == 401
    assert User.objects.filter(email="friend@example.com").count() == 1


def google_login(*addresses):
    """A Google SocialLogin as allauth builds it after the callback; addresses are (email, verified)."""
    first_email = addresses[0][0] if addresses else ""
    return SocialLogin(
        user=User(email=first_email),
        account=SocialAccount(provider="google", uid="google-uid-1"),
        email_addresses=[EmailAddress(email=email, verified=verified, primary=index == 0)
                         for index, (email, verified) in enumerate(addresses)],
    )


@pytest.mark.django_db
def test_google_signup_needs_a_verified_invited_email():
    Invite.objects.create(email="friend@example.com")
    adapter = InviteOnlySocialAccountAdapter()
    assert not adapter.is_open_for_signup(None, google_login(("friend@example.com", False)))
    assert not adapter.is_open_for_signup(None, google_login(("stranger@example.com", True)))
    assert not adapter.is_open_for_signup(None, google_login())
    assert adapter.is_open_for_signup(None, google_login(("Friend@Example.com", True)))
    assert adapter.is_open_for_signup(None, google_login(("stranger@example.com", True), ("friend@example.com", True)))


def run_google_login(sociallogin):
    """Run allauth's own social login flow (lookup, email authentication, auto sign-up) with no network."""
    request = RequestFactory().get("/accounts/google/login/callback/")
    SessionMiddleware(lambda r: None).process_request(request)
    request.session.save()
    request.user = AnonymousUser()
    request._messages = FallbackStorage(request)
    sociallogin.state = {"process": "login", "next": "/"}
    with context.request_context(request):
        sociallogin.provider = sociallogin.account.get_provider(request)
        complete_login(request, sociallogin, raises=True)
    return request


@pytest.mark.django_db
def test_google_sign_in_never_creates_an_uninvited_user():
    with pytest.raises(SignupClosedException):
        run_google_login(google_login(("stranger@example.com", True)))
    assert not User.objects.filter(email__iexact="stranger@example.com").exists()


@pytest.mark.django_db
def test_google_sign_in_creates_an_invited_user_and_keeps_existing_users():
    Invite.objects.create(email="friend@example.com")
    run_google_login(google_login(("friend@example.com", True)))
    assert User.objects.filter(email="friend@example.com").count() == 1

    # The owner (created by assign_owner, not invited) still signs in: no new user, no refusal.
    owner = make_user("owner@example.com")
    run_google_login(google_login(("owner@example.com", True)))
    assert User.objects.filter(email__iexact="owner@example.com").count() == 1
    assert User.objects.count() == 2
    assert owner.pk == User.objects.get(email="owner@example.com").pk


@pytest.mark.django_db
def test_assign_owner_user_completes_google_sign_in():
    # The owner comes from v1 data via assign_owner; with mandatory verification they must
    # not be stuck at "verify your email" on their first Google sign-in.
    call_command("assign_owner", "owner@example.com")
    owner = User.objects.get(email="owner@example.com")
    request = run_google_login(google_login(("owner@example.com", True)))
    assert request.user.is_authenticated
    assert request.user.pk == owner.pk
    assert User.objects.count() == 1


def verify_email_from_outbox(client):
    """Confirm the address with the key from the verification mail, as the frontend would."""
    key = re.search(r"/verify-email/(\S+)", mail.outbox[-1].body).group(1)
    return client.post(VERIFY_URL, {"key": unquote(key)}, format="json")  # the link is URL-encoded


@pytest.mark.django_db
@override_settings(JOBTRACKER_ADMIN_EMAILS="Boss@Example.com, other-admin@example.com")
def test_unverified_admin_email_signup_is_not_staff():
    # Anyone could type an admin email at sign-up; until it is verified it grants nothing.
    assert signup("boss@example.com").status_code == 401  # admins need no invite
    assert not User.objects.get(email="boss@example.com").is_staff

    client = APIClient()
    client.post("/admin/login/", {"username": "boss@example.com", "password": PASSWORD, "next": "/admin/"})
    response = client.get("/admin/")
    assert response.status_code == 302 and "/admin/login/" in response["Location"]
    assert client.post("/api/v1/user/list", {}, format="json").status_code == 401


@pytest.mark.django_db
@override_settings(JOBTRACKER_ADMIN_EMAILS="Boss@Example.com, other-admin@example.com")
def test_admin_becomes_staff_after_email_is_verified():
    client = APIClient()
    assert client.post(SIGNUP_URL, {"email": "boss@example.com", "password": PASSWORD},
                       format="json").status_code == 401
    assert not User.objects.get(email="boss@example.com").is_staff
    verify_email_from_outbox(client)  # 401: verified, sign-in still to do (no auto login)
    assert EmailAddress.objects.get(email="boss@example.com").verified
    assert User.objects.get(email="boss@example.com").is_staff  # granted by email_confirmed

    # An invited, verified non-admin stays a normal user.
    Invite.objects.create(email="friend@example.com")
    friend_client = APIClient()
    friend_client.post(SIGNUP_URL, {"email": "friend@example.com", "password": PASSWORD}, format="json")
    verify_email_from_outbox(friend_client)
    assert EmailAddress.objects.get(email="friend@example.com").verified
    assert not User.objects.get(email="friend@example.com").is_staff


@pytest.mark.django_db
@override_settings(JOBTRACKER_ADMIN_EMAILS=" Boss@Example.com ")
def test_admin_becomes_staff_on_login_with_verified_email():
    boss = User.objects.create_user("boss", "boss@example.com", PASSWORD)
    EmailAddress.objects.create(user=boss, email="boss@example.com", verified=True, primary=True)
    response = APIClient().post(LOGIN_URL, {"email": "boss@example.com", "password": PASSWORD}, format="json")
    assert response.status_code == 200
    boss.refresh_from_db()
    assert boss.is_staff


@pytest.mark.django_db
@override_settings(JOBTRACKER_ADMIN_EMAILS="boss@example.com")
def test_admin_with_unverified_email_is_not_made_staff():
    boss = User.objects.create_user("boss", "boss@example.com", PASSWORD)
    EmailAddress.objects.create(user=boss, email="boss@example.com", verified=False, primary=True)
    make_staff_if_admin(boss)
    boss.refresh_from_db()
    assert not boss.is_staff


# --- Admin endpoints ------------------------------------------------------------------------

@pytest.mark.django_db
def test_non_staff_cannot_manage_invites(api, user_a):
    invite = Invite.objects.create(email="friend@example.com")
    assert api.post("/api/v1/invite/list", {}, format="json").status_code == 403
    assert api.post("/api/v1/invite", {"email": "x@example.com"}, format="json").status_code == 403
    assert api.delete(f"/api/v1/invite/{invite.pk}").status_code == 403
    assert api.post("/api/v1/user/list", {}, format="json").status_code == 403
    assert api.put(f"/api/v1/user/{user_a.pk}/active", {"is_active": False}, format="json").status_code == 403
    assert Invite.objects.count() == 1
    assert APIClient().post("/api/v1/invite/list", {}, format="json").status_code == 401


@pytest.mark.django_db
def test_staff_can_list_add_and_revoke_invites():
    client = client_for(make_staff())
    assert client.post("/api/v1/invite", {"email": "friend@example.com"}, format="json").status_code == 201
    response = client.post("/api/v1/invite", {"email": "FRIEND@example.com"}, format="json")
    assert response.status_code == 400  # already invited, whatever the case
    response = client.post("/api/v1/invite/list", {}, format="json")
    assert response.status_code == 200
    assert response.json()["count"] == 1
    row = response.json()["results"][0]
    assert row["email"] == "friend@example.com"
    assert row["joined"] is False
    assert client.delete(f"/api/v1/invite/{row['id']}").status_code == 200
    assert not Invite.objects.exists()


@pytest.mark.django_db
def test_used_invite_cannot_be_deleted():
    client = client_for(make_staff())
    invite = Invite.objects.create(email="friend@example.com")
    make_user("Friend@Example.com")  # joined, email stored with a different case
    response = client.delete(f"/api/v1/invite/{invite.pk}")
    assert response.status_code == 400
    assert response.json()["message"] == INVITE_USED_MESSAGE
    assert Invite.objects.filter(pk=invite.pk).exists()


@pytest.mark.django_db
def test_deactivated_user_gets_401_on_next_api_call():
    user = User.objects.create_user("friend@example.com", "friend@example.com", PASSWORD)
    client = APIClient()
    assert client.login(username="friend@example.com", password=PASSWORD)
    assert client.get("/api/v1/me").status_code == 200

    staff_client = client_for(make_staff())
    response = staff_client.put(f"/api/v1/user/{user.pk}/active", {"is_active": False}, format="json")
    assert response.status_code == 200
    assert response.json()["data"]["is_active"] is False

    # Same session cookie, next call: refused.
    assert client.get("/api/v1/me").status_code == 401
    assert client.post("/api/v1/application/list", {}, format="json").status_code == 401

    # Reactivate: the data is kept and the user can sign in again.
    staff_client.put(f"/api/v1/user/{user.pk}/active", {"is_active": True}, format="json")
    assert client.login(username="friend@example.com", password=PASSWORD)
    assert client.get("/api/v1/me").status_code == 200


@pytest.mark.django_db
def test_staff_cannot_deactivate_themselves():
    staff = make_staff()
    response = client_for(staff).put(f"/api/v1/user/{staff.pk}/active", {"is_active": False}, format="json")
    assert response.status_code == 400
    staff.refresh_from_db()
    assert staff.is_active


@pytest.mark.django_db
def test_staff_cannot_read_other_users_applications(other_user):
    app = make_app(company="ACME Test Ltd", owner=other_user)
    client = client_for(make_staff())
    assert client.get(f"/api/v1/application/{app.pk}").status_code == 404
    assert client.post("/api/v1/application/list", {}, format="json").json()["count"] == 0


@pytest.mark.django_db
def test_user_list_has_no_job_data_fields(other_user):
    make_app(company="ACME Test Ltd", owner=other_user)
    response = client_for(make_staff()).post("/api/v1/user/list", {}, format="json")
    assert response.status_code == 200
    assert response.json()["count"] == 2
    for row in response.json()["results"]:
        assert set(row) == {"id", "email", "is_active", "date_joined", "last_login"}
    assert "ACME" not in json.dumps(response.json())


def test_admin_registers_only_invite_and_user():
    from django.contrib import admin
    registered = {model._meta.label for model in admin.site._registry}
    assert "accounts.Invite" in registered
    assert not any(label.startswith("applications.") for label in registered)


def test_google_callback_url_is_unchanged():
    assert reverse("google_callback") == "/accounts/google/login/callback/"


# --- Export and delete ----------------------------------------------------------------------

def fill_job_data(user, company):
    app = make_app(company=company, owner=user)
    Contact.objects.create(owner=user, name=f"{company} contact")
    Reminder.objects.create(owner=user, application=app, title=f"{company} reminder",
                            due_at=timezone.now() + timedelta(days=1))
    Interview.objects.create(application=app, round_name=f"{company} round", scheduled_at=timezone.now())
    Offer.objects.create(application=app, location=f"{company} city")
    resume = Resume(owner=user, label=f"{company} CV")
    resume.file.save(f"{company.replace(' ', '_')}.pdf", ContentFile(b"%PDF test"), save=True)
    return app, resume


@pytest.mark.django_db
def test_export_contains_only_my_rows_and_files(api, user_a, other_user):
    my_app, my_resume = fill_job_data(user_a, "ACME Test Ltd")
    their_app, their_resume = fill_job_data(other_user, "Other Corp")

    response = api.get("/api/v1/account/export")
    assert response.status_code == 200
    assert response["Content-Type"] == "application/zip"
    archive = zipfile.ZipFile(io.BytesIO(b"".join(response.streaming_content)
                                          if response.streaming else response.content))
    data = json.loads(archive.read("data.json"))
    assert set(data) == {"exported_on", "hunt_settings", "companies", "applications", "contacts", "reminders",
                         "interviews", "offers", "resumes", "status_changes"}
    assert [row["id"] for row in data["applications"]] == [my_app.pk]
    assert [row["name"] for row in data["companies"]] == ["ACME Test Ltd"]
    assert data["status_changes"]
    assert {row["application_id"] for row in data["status_changes"]} == {my_app.pk}
    assert set(data["status_changes"][0]) == {"id", "application_id", "from_status", "to_status", "changed_at"}
    assert len(data["contacts"]) == len(data["reminders"]) == len(data["interviews"]) == len(data["offers"]) == 1
    assert [row["id"] for row in data["resumes"]] == [my_resume.pk]
    assert "Other Corp" not in json.dumps(data)

    resume_entries = [name for name in archive.namelist() if name.startswith("resumes/")]
    assert resume_entries == [f"resumes/{os.path.basename(my_resume.file.name)}"]
    assert archive.read(resume_entries[0]) == b"%PDF test"

    # The service gives the same result without HTTP.
    assert "data.json" in zipfile.ZipFile(io.BytesIO(build_user_export(user_a))).namelist()


@pytest.mark.django_db
def test_delete_account_needs_matching_email_and_removes_data_and_files(user_a, other_user):
    my_app, my_resume = fill_job_data(user_a, "ACME Test Ltd")
    their_app, their_resume = fill_job_data(other_user, "Other Corp")
    my_file = my_resume.file.name
    client = client_for(user_a)

    response = client.post("/api/v1/account/delete", {"confirm_email": "b@example.com"}, format="json")
    assert response.status_code == 400
    assert User.objects.filter(pk=user_a.pk).exists()

    response = client.post("/api/v1/account/delete", {"confirm_email": " A@Example.com "}, format="json")
    assert response.status_code == 200
    assert "message" in response.json()
    assert not User.objects.filter(pk=user_a.pk).exists()
    assert not Application.objects.filter(pk=my_app.pk).exists()
    assert not Resume.objects.filter(pk=my_resume.pk).exists()
    assert not default_storage.exists(my_file)

    # The other user's rows and files are untouched, and the session is over.
    assert Application.objects.filter(pk=their_app.pk).exists()
    assert default_storage.exists(their_resume.file.name)
    assert client.get("/api/v1/me").status_code == 401


@pytest.mark.django_db
def test_invite_notice_email_has_signup_link_and_no_application_data():
    staff = make_staff()
    make_app(company="ACME Test Ltd", role="Secret Role", owner=staff)
    response = client_for(staff).post("/api/v1/invite", {"email": "friend@example.com"}, format="json")
    assert response.status_code == 201
    assert len(mail.outbox) == 1
    notice = mail.outbox[0]
    assert notice.to == ["friend@example.com"]
    assert f"{settings.FRONTEND_URL}/sign-up" in notice.body
    assert "ACME" not in notice.body and "Secret Role" not in notice.body
    assert "ACME" not in notice.subject
