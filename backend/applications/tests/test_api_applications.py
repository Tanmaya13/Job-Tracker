from datetime import timedelta

import pytest
from django.core.files.base import ContentFile
from django.utils import timezone
from rest_framework.test import APIClient

from applications.models import Application, Contact, Resume, StatusChange
from applications.tests.factories import make_app

pytestmark = pytest.mark.django_db


def test_quick_add_needs_only_company_and_role(api, user_a):
    response = api.post("/api/v1/application", {"company_name": "ACME Test Ltd", "role_title": "SDE"}, format="json")
    assert response.status_code == 201
    body = response.json()
    assert body["data"]["status"] == "applied"
    assert body["data"]["date_applied"] == timezone.localdate().isoformat()
    assert body["data"]["company"]["name"] == "ACME Test Ltd"
    assert body["offer_follow_up"] is True
    assert Application.objects.get(pk=body["data"]["id"]).owner == user_a


def test_future_date_applied_is_refused(api):
    tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
    response = api.post("/api/v1/application", {
        "company_name": "ACME Test Ltd", "role_title": "SDE", "date_applied": tomorrow}, format="json")
    assert response.status_code == 400
    assert response.json()["message"].endswith("Date applied cannot be in the future.")
    assert Application.objects.count() == 0


def test_backfilled_application_dates_its_first_status_change_to_date_applied(api):
    past = timezone.localdate() - timedelta(days=20)
    response = api.post("/api/v1/application", {
        "company_name": "ACME Test Ltd", "role_title": "SDE", "date_applied": past.isoformat()}, format="json")
    assert response.status_code == 201
    assert response.json()["offer_follow_up"] is False
    change = StatusChange.objects.get(application_id=response.json()["data"]["id"])
    assert timezone.localdate(change.changed_at) == past


def test_list_search_filters_and_sorts(api, user_a):
    make_app(company="Zeta", role="Backend", owner=user_a, source="linkedin")
    make_app(company="Alpha", role="Frontend", owner=user_a, status="screening")
    make_app(company="Mid", role="Dev", owner=user_a)
    Application.objects.filter(company__name="Mid").update(notes="loves zeta-like tools")

    found = api.post("/api/v1/application/list", {"search": "zeta"}, format="json").json()
    assert found["count"] == 2
    by_status = api.post("/api/v1/application/list", {"status": ["screening"]}, format="json").json()
    assert [r["company"]["name"] for r in by_status["results"]] == ["Alpha"]
    by_source = api.post("/api/v1/application/list", {"source": ["linkedin"]}, format="json").json()
    assert [r["company"]["name"] for r in by_source["results"]] == ["Zeta"]
    ordered = api.post("/api/v1/application/list", {"order_by": "company", "order_type": "asc"}, format="json").json()
    assert [r["company"]["name"] for r in ordered["results"]] == ["Alpha", "Mid", "Zeta"]
    row = ordered["results"][0]
    assert row["status_label"] == "Screening" and row["resume"] is None and row["contact_ids"] == []


def test_list_never_contains_other_users_rows(api, user_a, other_user):
    make_app(company="Mine", owner=user_a)
    make_app(company="Theirs", owner=other_user)
    body = api.post("/api/v1/application/list", {}, format="json").json()
    assert [r["company"]["name"] for r in body["results"]] == ["Mine"]


def test_detail_update_and_delete(api, user_a):
    app = make_app(owner=user_a)
    detail = api.get(f"/api/v1/application/{app.pk}").json()
    assert [t["to_status"] for t in detail["timeline"]] == ["applied"]
    response = api.put(f"/api/v1/application/{app.pk}", {
        "company_name": "New Co", "role_title": "Lead", "status": "rejected", "notes": "n"}, format="json")
    assert response.status_code == 200
    app.refresh_from_db()
    assert (app.role_title, app.company.name, app.notes) == ("Lead", "New Co", "n")
    assert app.status == "applied"  # status is changed only through the status action
    assert api.delete(f"/api/v1/application/{app.pk}").status_code == 200
    assert not Application.objects.filter(pk=app.pk).exists()


def test_status_change_records_timeline_and_offers_follow_up_on_applied(api, user_a):
    app = make_app(owner=user_a, status="wishlist")
    url = f"/api/v1/application/{app.pk}/status"
    moved = api.post(url, {"status": "applied"}, format="json").json()
    assert moved["data"]["status"] == "applied"
    assert moved["follow_up"]["title"] == "Follow up · Acme"
    assert moved["follow_up"]["due_at"]
    later = api.post(url, {"status": "screening"}, format="json").json()
    assert later["follow_up"] is None
    same = api.post(url, {"status": "screening"}, format="json")
    assert same.status_code == 200
    assert same.json()["message"] == "Status is already set to that value."
    assert same.json()["data"]["status"] == "screening" and same.json()["follow_up"] is None
    assert api.post(url, {"status": "nonsense"}, format="json").status_code == 400
    timeline = api.get(f"/api/v1/application/{app.pk}").json()["timeline"]
    assert [t["to_status"] for t in timeline] == ["wishlist", "applied", "screening"]


def test_board_hides_closed_columns_unless_asked(api, user_a):
    make_app(company="Open", owner=user_a, status="applied", source="linkedin")
    make_app(company="Done", owner=user_a, status="rejected")
    columns = api.get("/api/v1/board").json()["columns"]
    assert [c["status"] for c in columns] == ["wishlist", "applied", "screening", "technical", "hr_final", "offer"]
    applied = next(c for c in columns if c["status"] == "applied")
    assert applied["label"] == "Applied"
    assert applied["applications"][0]["company_name"] == "Open"
    assert applied["applications"][0]["days_in_stage"] == 0
    shown = api.get("/api/v1/board?show_closed=1").json()["columns"]
    assert [c["status"] for c in shown][-4:] == ["accepted", "rejected", "withdrawn", "ghosted"]
    rejected = next(c for c in shown if c["status"] == "rejected")
    assert [a["company_name"] for a in rejected["applications"]] == ["Done"]
    filtered = api.get("/api/v1/board?source=referral").json()["columns"]
    assert all(c["applications"] == [] for c in filtered)


def test_board_days_in_stage_counts_from_latest_status_change(api, user_a):
    app = make_app(owner=user_a)
    StatusChange.objects.filter(application=app).update(changed_at=timezone.now() - timedelta(days=5))
    columns = api.get("/api/v1/board").json()["columns"]
    applied = next(c for c in columns if c["status"] == "applied")
    assert applied["applications"][0]["days_in_stage"] == 5


def test_board_never_contains_other_users_rows(api, other_user):
    make_app(owner=other_user)
    columns = api.get("/api/v1/board").json()["columns"]
    assert all(c["applications"] == [] for c in columns)


def test_other_users_application_is_404_for_get_put_delete_status(api, other_user):
    app = make_app(owner=other_user)
    url = f"/api/v1/application/{app.pk}"
    assert api.get(url).status_code == 404
    assert api.put(url, {"company_name": "X", "role_title": "Y"}, format="json").status_code == 404
    assert api.delete(url).status_code == 404
    assert api.post(f"{url}/status", {"status": "screening"}, format="json").status_code == 404
    app.refresh_from_db()
    assert app.status == "applied" and app.role_title == "SDE-2"


def test_linking_another_users_resume_or_contact_is_refused(api, user_a, other_user):
    resume = Resume(label="B CV", owner=other_user)
    resume.file.save("b.pdf", ContentFile(b"b"))
    contact = Contact.objects.create(owner=other_user, name="B Person")
    base = {"company_name": "ACME Test Ltd", "role_title": "SDE"}

    bad_resume = api.post("/api/v1/application", {**base, "resume_id": resume.pk}, format="json")
    assert bad_resume.status_code == 400 and "Resume not found." in bad_resume.json()["message"]
    bad_contact = api.post("/api/v1/application", {**base, "contact_ids": [contact.pk]}, format="json")
    assert bad_contact.status_code == 400 and "Contact not found." in bad_contact.json()["message"]
    assert Application.objects.count() == 0

    own_contact = Contact.objects.create(owner=user_a, name="A Person")
    ok = api.post("/api/v1/application", {**base, "contact_ids": [own_contact.pk]}, format="json")
    assert ok.status_code == 201 and ok.json()["data"]["contact_ids"] == [own_contact.pk]


def test_correcting_another_users_timeline_is_404(api, user_a, other_user):
    theirs = StatusChange.objects.get(application=make_app(owner=other_user))
    mine = StatusChange.objects.get(application=make_app(owner=user_a))
    body = {"changed_at": "2026-11-01T10:00:00+05:30"}
    assert api.put(f"/api/v1/status-change/{theirs.pk}", body, format="json").status_code == 404
    ok = api.put(f"/api/v1/status-change/{mine.pk}", body, format="json")
    assert ok.status_code == 200
    mine.refresh_from_db()
    assert mine.changed_at.isoformat().startswith("2026-11-01T04:30:00")


def test_application_endpoints_need_sign_in():
    assert APIClient().post("/api/v1/application/list", {}, format="json").status_code == 401


def test_status_action_stamps_modified_by(api, user_a):
    app = make_app(owner=user_a, status="wishlist")
    api.post(f"/api/v1/application/{app.pk}/status", {"status": "applied"}, format="json")
    app.refresh_from_db()
    assert app.modified_by == user_a.pk


def test_update_serializer_has_no_status_field():
    from applications.serializers.application import ApplicationCreateSerializer, ApplicationUpdateSerializer
    assert "status" in ApplicationCreateSerializer().fields
    assert "status" not in ApplicationUpdateSerializer().fields
