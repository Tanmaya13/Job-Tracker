from datetime import timedelta

import pytest
from django.utils import timezone

from applications.models import Reminder
from applications.tests.factories import make_app

pytestmark = pytest.mark.django_db


def make_reminder(owner, title, hours, done=False, application=None):
    return Reminder.objects.create(owner=owner, title=title, done=done, application=application,
                                   due_at=timezone.now() + timedelta(hours=hours))


def titles(response):
    return [row["title"] for row in response.json()["results"]]


def test_reminder_state_filter_groups_overdue_upcoming_done(api, user_a):
    make_reminder(user_a, "late", -5)
    make_reminder(user_a, "soon", 5)
    make_reminder(user_a, "finished", -5, done=True)
    assert titles(api.post("/api/v1/reminder/list", {"state": "overdue"}, format="json")) == ["late"]
    assert titles(api.post("/api/v1/reminder/list", {"state": "upcoming"}, format="json")) == ["soon"]
    assert titles(api.post("/api/v1/reminder/list", {"state": "done"}, format="json")) == ["finished"]
    assert api.post("/api/v1/reminder/list", {}, format="json").json()["count"] == 3


def test_reminder_list_filters_by_application(api, user_a):
    app = make_app(owner=user_a)
    make_reminder(user_a, "for app", 1, application=app)
    make_reminder(user_a, "standalone", 1)
    result = api.post("/api/v1/reminder/list", {"application_id": app.pk}, format="json")
    assert titles(result) == ["for app"]
    assert result.json()["results"][0]["application"]["company_name"] == "Acme"


def test_standalone_reminder_needs_no_application(api, user_a):
    due = (timezone.now() + timedelta(days=1)).isoformat()
    response = api.post("/api/v1/reminder", {"title": "Update CV", "due_at": due}, format="json")
    assert response.status_code == 201
    assert response.json()["data"]["application"] is None
    assert Reminder.objects.get().owner == user_a


def test_toggle_done_is_a_normal_put(api, user_a):
    reminder = make_reminder(user_a, "t", 1)
    response = api.put(f"/api/v1/reminder/{reminder.pk}",
                       {"title": "t", "due_at": reminder.due_at.isoformat(), "done": True}, format="json")
    assert response.status_code == 200
    reminder.refresh_from_db()
    assert reminder.done is True


def test_reminder_on_another_users_application_is_refused(api, other_user):
    foreign = make_app(owner=other_user)
    due = (timezone.now() + timedelta(days=1)).isoformat()
    response = api.post("/api/v1/reminder", {"title": "t", "due_at": due, "application_id": foreign.pk}, format="json")
    assert response.status_code == 400
    assert "Application not found." in response.json()["message"]
    assert not Reminder.objects.exists()


def test_other_users_reminder_is_404(api, other_user):
    reminder = make_reminder(other_user, "theirs", 1)
    assert api.get(f"/api/v1/reminder/{reminder.pk}").status_code == 404
    assert api.delete(f"/api/v1/reminder/{reminder.pk}").status_code == 404
    assert api.post("/api/v1/reminder/list", {}, format="json").json()["count"] == 0


def test_me_counts_only_my_overdue_reminders(api, user_a, other_user):
    make_reminder(user_a, "late", -5)
    make_reminder(user_a, "late but done", -5, done=True)
    make_reminder(user_a, "later", 5)
    make_reminder(other_user, "their late", -5)
    assert api.get("/api/v1/me").json()["overdue_reminders"] == 1
