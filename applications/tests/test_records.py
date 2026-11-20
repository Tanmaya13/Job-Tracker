import pytest
from django.utils import timezone

from applications.models import Contact, Offer, Reminder
from applications.tests.factories import make_app

pytestmark = pytest.mark.django_db


def test_add_interview(client, owner):
    app = make_app()
    client.post(f"/applications/{app.pk}/interviews/new/", {"round_name": "Tech 1", "scheduled_at": "2026-11-25T15:00", "mode": "video", "outcome": "pending"})
    assert app.interviews.get().round_name == "Tech 1"


def test_edit_and_delete_interview(client, owner):
    app = make_app()
    client.post(f"/applications/{app.pk}/interviews/new/", {"round_name": "Tech 1", "scheduled_at": "2026-11-25T15:00", "mode": "video", "outcome": "pending"})
    iv = app.interviews.get()
    assert client.get(f"/interviews/{iv.pk}/edit/").status_code == 200
    client.post(f"/interviews/{iv.pk}/edit/", {"round_name": "Tech 2", "scheduled_at": "2026-11-25T15:00", "mode": "phone", "outcome": "passed", "self_rating": "4"})
    iv.refresh_from_db()
    assert (iv.round_name, iv.self_rating) == ("Tech 2", 4)
    assert client.get(f"/interviews/{iv.pk}/delete/").status_code == 405
    client.post(f"/interviews/{iv.pk}/delete/")
    assert not app.interviews.exists()


def test_interview_rating_validated(client, owner):
    app = make_app()
    client.post(f"/applications/{app.pk}/interviews/new/", {"round_name": "T", "scheduled_at": "2026-11-25T15:00", "mode": "video", "outcome": "pending", "self_rating": "9"})
    assert not app.interviews.exists()


def test_reminder_create_json_for_board(client, owner):
    app = make_app()
    r = client.post("/reminders/new/", {"application": app.pk, "title": "Follow up · Acme", "due_at": "2026-11-30T12:00"}, HTTP_ACCEPT="application/json")
    assert r.json()["ok"] and Reminder.objects.get().application == app


def test_reminder_create_invalid_json_and_html(client, owner):
    r = client.post("/reminders/new/", {"title": "", "due_at": "nope"}, HTTP_ACCEPT="application/json")
    assert r.status_code == 400 and r.json()["ok"] is False
    r = client.post("/reminders/new/", {"title": "", "due_at": "nope"})
    assert r.status_code == 302 and not Reminder.objects.exists()


def test_reminder_create_next_redirect_safe(client, owner):
    app = make_app()
    data = {"application": app.pk, "title": "x", "due_at": "2026-11-30T12:00"}
    r = client.post("/reminders/new/", {**data, "next": f"/applications/{app.pk}/"})
    assert r["Location"] == f"/applications/{app.pk}/"
    r = client.post("/reminders/new/", {**data, "next": "https://evil.example/"})
    assert r["Location"] == f"/applications/{app.pk}/"


def test_reminder_toggle(client, owner):
    rem = Reminder.objects.create(title="x", due_at="2026-11-30T12:00+05:30")
    assert client.get(f"/reminders/{rem.pk}/toggle/").status_code == 405
    client.post(f"/reminders/{rem.pk}/toggle/")
    rem.refresh_from_db()
    assert rem.done
    client.post(f"/reminders/{rem.pk}/toggle/")
    rem.refresh_from_db()
    assert not rem.done


def test_reminder_list_groups(client, owner):
    now = timezone.now()
    Reminder.objects.create(title="late one", due_at=now - timezone.timedelta(days=1))
    Reminder.objects.create(title="soon one", due_at=now + timezone.timedelta(days=1))
    Reminder.objects.create(title="finished one", due_at=now, done=True)
    r = client.get("/reminders/")
    assert [x.title for x in r.context["overdue"]] == ["late one"]
    assert [x.title for x in r.context["upcoming"]] == ["soon one"]
    assert [x.title for x in r.context["done"]] == ["finished one"]


def test_offer_create_then_update(client, owner):
    app = make_app()
    assert client.get(f"/applications/{app.pk}/offer/").status_code == 200
    client.post(f"/applications/{app.pk}/offer/", {"fixed_ctc": "24", "variable": "3"})
    client.post(f"/applications/{app.pk}/offer/", {"fixed_ctc": "26", "variable": "3"})
    assert Offer.objects.get().total_ctc == 29


def test_link_new_contact(client, owner):
    app = make_app()
    client.post(f"/applications/{app.pk}/contacts/link/", {"new_name": "Priya", "new_role": "recruiter"})
    c = app.contacts.get()
    assert (c.name, c.role, c.company) == ("Priya", "recruiter", app.company)


def test_link_existing_and_unlink_contact(client, owner):
    app = make_app()
    c = Contact.objects.create(name="Ravi")
    client.post(f"/applications/{app.pk}/contacts/link/", {"contact_id": c.pk})
    assert list(app.contacts.all()) == [c]
    assert client.get(f"/applications/{app.pk}/contacts/{c.pk}/unlink/").status_code == 405
    client.post(f"/applications/{app.pk}/contacts/{c.pk}/unlink/")
    assert not app.contacts.exists()


def test_link_contact_needs_input(client, owner):
    app = make_app()
    r = client.post(f"/applications/{app.pk}/contacts/link/", {}, follow=True)
    assert not Contact.objects.exists()
    assert "Choose a contact" in r.content.decode()


def test_detail_shows_status_labels_and_sections(client, owner):
    app = make_app()
    client.post(f"/applications/{app.pk}/status/", {"status": "hr_final"})
    html = client.get(f"/applications/{app.pk}/").content.decode()
    assert "HR / Final" in html
    assert "hr_final" not in html.split("Timeline")[1].split("Interviews")[0]
