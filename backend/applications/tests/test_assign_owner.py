import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management import CommandError, call_command

from applications.models import Application, Company, HuntSettings, Resume
from applications.tests.factories import make_user

pytestmark = pytest.mark.django_db


def test_assign_owner_claims_only_unowned_rows_and_moves_resumes(settings, tmp_path, capsys):
    settings.MEDIA_ROOT = str(tmp_path)
    other = make_user("b@example.com")
    (tmp_path / "resumes").mkdir()
    (tmp_path / "resumes" / "cv.pdf").write_bytes(b"old")
    old_resume = Resume.objects.create(label="Old CV", file="resumes/cv.pdf")
    owned_resume = Resume(label="B CV", owner=other)
    owned_resume.file.save("b.pdf", ContentFile(b"b"))
    old_company = Company.objects.create(name="Old v1")
    old_app = Application.objects.create(company=old_company, role_title="Dev")
    owned_app = Application.objects.create(
        owner=other, company=Company.objects.create(owner=other, name="B Co"), role_title="Dev")
    old_settings = HuntSettings.objects.create()

    call_command("assign_owner", "test-owner@example.com")

    user = get_user_model().objects.get(username="test-owner@example.com")
    assert user.email == "test-owner@example.com"
    # A verified primary address, so the owner's first sign-in is not stopped at email verification.
    address = EmailAddress.objects.get(user=user)
    assert (address.email, address.verified, address.primary) == ("test-owner@example.com", True, True)
    for row in (old_resume, old_company, old_app, old_settings, owned_app, owned_resume):
        row.refresh_from_db()
    assert old_resume.owner == old_company.owner == old_app.owner == old_settings.owner == user
    assert owned_app.owner == other and owned_resume.owner == other
    assert old_resume.file.name == f"resumes/{user.pk}/cv.pdf"
    assert (tmp_path / "resumes" / str(user.pk) / "cv.pdf").read_bytes() == b"old"
    assert not (tmp_path / "resumes" / "cv.pdf").exists()
    assert owned_resume.file.name == f"resumes/{other.pk}/b.pdf"
    assert "Application: 1 rows assigned" in capsys.readouterr().out


def test_assign_owner_reuses_an_existing_user():
    make_user("test-owner@example.com")
    call_command("assign_owner", "test-owner@example.com")
    assert get_user_model().objects.filter(username="test-owner@example.com").count() == 1


def test_assign_owner_reuses_existing_user_with_generated_username():
    # A v1 owner signed in with Google, so their username was generated, not their email.
    User = get_user_model()
    owner = User.objects.create(username="owner1", email="owner@example.com")
    company = Company.objects.create(name="ACME Test Ltd")

    call_command("assign_owner", "Owner@Example.com")

    assert User.objects.count() == 1
    company.refresh_from_db()
    assert company.owner == owner
    assert EmailAddress.objects.get(user=owner).verified


def test_assign_owner_refuses_when_two_users_share_the_email():
    User = get_user_model()
    User.objects.create(username="one", email="owner@example.com")
    User.objects.create(username="two", email="OWNER@example.com")
    company = Company.objects.create(name="ACME Test Ltd")

    with pytest.raises(CommandError):
        call_command("assign_owner", "owner@example.com")

    company.refresh_from_db()
    assert company.owner is None
    assert User.objects.count() == 2


def test_assign_owner_replaces_auto_created_hunt_settings_with_v1_row():
    user = make_user("test-owner@example.com")
    HuntSettings.load(user)  # the row created automatically for a signed-in user, with default values
    v1_row = HuntSettings.objects.create(notice_period_days=60)

    call_command("assign_owner", "test-owner@example.com")

    row = HuntSettings.objects.get(owner=user)
    assert row.pk == v1_row.pk
    assert row.notice_period_days == 60
    assert HuntSettings.objects.count() == 1


def test_assign_owner_keeps_users_hunt_settings_when_no_v1_row():
    user = make_user("test-owner@example.com")
    mine = HuntSettings.load(user)

    call_command("assign_owner", "test-owner@example.com")

    assert HuntSettings.objects.get(owner=user).pk == mine.pk


def test_assign_owner_stops_on_company_name_clash_and_changes_nothing():
    user = make_user("test-owner@example.com")
    Company.objects.create(owner=user, name="ACME Test Ltd")
    clash = Company.objects.create(name="acme test ltd")
    other = Company.objects.create(name="Fine Co")
    v1_settings = HuntSettings.objects.create()

    with pytest.raises(CommandError) as error:
        call_command("assign_owner", "test-owner@example.com")

    assert "acme test ltd" in str(error.value)
    for row in (clash, other, v1_settings):
        row.refresh_from_db()
        assert row.owner is None
