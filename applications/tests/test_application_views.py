from datetime import timedelta

import pytest
from decimal import Decimal
from django.utils import timezone
from applications.forms import ApplicationForm
from applications.models import Application, Company, Interview, Offer, Reminder
from applications.tests.factories import make_app
pytestmark = pytest.mark.django_db


def test_quick_add_needs_only_company_and_role(client, owner):
    r = client.post("/applications/quick-add/", {"company_name": "Acme", "role_title": "SDE-2"})
    app = Application.objects.get()
    assert r.status_code == 302 and r["Location"] == f"/applications/{app.pk}/?follow_up=1"
    assert app.status == "applied" and app.status_changes.count() == 1


def test_quick_add_reuses_company_case_insensitively(client, owner):
    make_app(company="Acme")
    client.post("/applications/quick-add/", {"company_name": "acme", "role_title": "SDE-3"})
    assert Company.objects.count() == 1


def test_quick_add_invalid_does_not_create(client, owner):
    r = client.post("/applications/quick-add/", {"company_name": "", "role_title": "x"})
    assert r.status_code == 302 and r["Location"] == "/applications/"
    assert Application.objects.count() == 0


def test_list_search_and_filter(client, owner):
    make_app(company="Acme", role="Backend"); make_app(company="Globex", role="Frontend", status="screening")
    assert [a.company.name for a in client.get("/applications/?q=back").context["applications"]] == ["Acme"]
    assert [a.company.name for a in client.get("/applications/?status=screening").context["applications"]] == ["Globex"]


def test_list_sort_by_company(client, owner):
    make_app(company="Zed"); make_app(company="Acme")
    names = [a.company.name for a in client.get("/applications/?sort=company").context["applications"]]
    assert names == ["Acme", "Zed"]


def test_create_and_edit(client, owner):
    r = client.post("/applications/new/", {
        "company_name": "Initech", "role_title": "Dev", "source": "other", "priority": "med",
    })
    app = Application.objects.get()
    assert r["Location"] == f"/applications/{app.pk}/?follow_up=1" and app.status == "applied"
    r = client.post(f"/applications/{app.pk}/edit/", {
        "company_name": "Initrode", "role_title": "Dev 2", "source": "other", "priority": "high",
    })
    app.refresh_from_db()
    assert app.company.name == "Initrode" and app.priority == "high" and app.status == "applied"
    assert client.get(f"/applications/{app.pk}/edit/").status_code == 200


def test_delete_is_post_only(client, owner):
    app = make_app()
    assert client.get(f"/applications/{app.pk}/delete/").status_code == 405
    r = client.post(f"/applications/{app.pk}/delete/")
    assert r["Location"] == "/applications/" and Application.objects.count() == 0


def test_detail_renders(client, owner):
    app = make_app()
    r = client.get(f"/applications/{app.pk}/")
    assert r.status_code == 200 and "Acme" in r.content.decode()


def test_status_change_to_applied_offers_follow_up(client, owner):
    app = make_app(status="wishlist")
    r = client.post(f"/applications/{app.pk}/status/", {"status": "applied"})
    assert r["Location"] == f"/applications/{app.pk}/?follow_up=1"
    assert "Follow up · Acme" in client.get(r["Location"]).content.decode()


def test_status_change_unknown_is_not_500(client, owner):
    app = make_app()
    r = client.post(f"/applications/{app.pk}/status/", {"status": "bogus"})
    assert r.status_code == 302 and r["Location"] == f"/applications/{app.pk}/"
    app.refresh_from_db()
    assert app.status == "applied"


def test_timeline_edit_updates_and_is_scoped(client, owner):
    a, b = make_app(company="A"), make_app(company="B")
    sc = b.status_changes.get()
    assert client.post(f"/applications/{a.pk}/timeline/{sc.pk}/", {"changed_at": "2026-10-01T10:00"}).status_code == 404
    own = a.status_changes.get()
    r = client.post(f"/applications/{a.pk}/timeline/{own.pk}/", {"changed_at": "2026-10-01T10:00"})
    assert r["Location"] == f"/applications/{a.pk}/"
    own.refresh_from_db()
    assert own.changed_at.year == 2026 and own.changed_at.month == 10


def test_quick_add_wishlist_has_no_follow_up(client, owner):
    r = client.post("/applications/quick-add/", {"company_name": "Acme", "role_title": "SDE", "status": "wishlist"})
    app = Application.objects.get()
    assert r["Location"] == f"/applications/{app.pk}/"


def _form_post(client, **extra):
    data = {"company_name": "Acme", "role_title": "SDE", "status": "applied", **extra}
    return client.post("/applications/new/", data)


def test_create_applied_today_offers_follow_up(client, owner):
    r = _form_post(client, date_applied=timezone.localdate().isoformat())
    app = Application.objects.get()
    assert r["Location"] == f"/applications/{app.pk}/?follow_up=1"


def test_create_applied_backfilled_has_no_follow_up(client, owner):
    r = _form_post(client, date_applied=(timezone.localdate() - timedelta(days=3)).isoformat())
    app = Application.objects.get()
    assert r["Location"] == f"/applications/{app.pk}/"


def test_create_rejects_future_date_applied(client, owner):
    r = _form_post(client, date_applied=(timezone.localdate() + timedelta(days=2)).isoformat())
    assert r.status_code == 200 and Application.objects.count() == 0
    assert "cannot be in the future" in r.content.decode()


def test_form_clean_date_applied_rejects_future():
    form = ApplicationForm(data={"company_name": "A", "role_title": "B", "date_applied": (timezone.localdate() + timedelta(days=1)).isoformat()})
    assert not form.is_valid() and "date_applied" in form.errors


def test_detail_shows_job_link(client, owner):
    app = make_app()
    assert "Open posting" not in client.get(f"/applications/{app.pk}/").content.decode()
    app.job_url = "https://example.com/job/1"
    app.save()
    html = client.get(f"/applications/{app.pk}/").content.decode()
    assert 'href="https://example.com/job/1"' in html and "noopener" in html


def test_detail_shows_interview_questions_and_notes(client, owner):
    app = make_app()
    Interview.objects.create(application=app, round_name="Tech", scheduled_at=timezone.now(), questions="Q one\nQ two", notes="Went well")
    html = client.get(f"/applications/{app.pk}/").content.decode()
    assert "Q one<br>Q two" in html and "Went well" in html


def test_detail_linebreaks_esops(client, owner):
    app = make_app()
    Offer.objects.create(application=app, fixed_ctc=Decimal("10"), esops_other="a\nb")
    assert "a<br>b" in client.get(f"/applications/{app.pk}/").content.decode()


def test_status_change_edit_rejects_future(client, owner):
    app = make_app()
    sc = app.status_changes.get()
    before = sc.changed_at
    future = (timezone.localtime() + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
    r = client.post(f"/applications/{app.pk}/timeline/{sc.pk}/", {"changed_at": future}, follow=True)
    sc.refresh_from_db()
    assert sc.changed_at == before
    assert "cannot be dated in the future" in r.content.decode()


def test_reminder_create_without_application_redirects_to_list(client, owner):
    r = client.post("/reminders/new/", {"title": "Call recruiter", "due_at": "2026-11-30T12:00", "next": "/reminders/"})
    rem = Reminder.objects.get()
    assert rem.application is None and r["Location"] == "/reminders/"
    assert "Add a reminder" in client.get("/reminders/").content.decode()


def test_non_ascii_digit_inputs_are_not_500(client, owner):
    app = make_app()
    r = client.post("/reminders/new/", {"application": "٣", "title": "", "due_at": "x"})
    assert r.status_code == 302
    r = client.post(f"/applications/{app.pk}/contacts/link/", {"contact_id": "٣"})
    assert r.status_code == 302


def test_board_card_shows_high_and_days(client, owner):
    app = make_app()
    app.priority = "high"
    app.save()
    html = client.get("/board/").content.decode()
    assert "HIGH" in html and "0d" in html
