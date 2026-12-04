import json
from datetime import date

import pytest

from applications.models import HuntSettings, Interview, Reminder
from applications.services.dashboard import build_dashboard, greeting_for
from applications.tests.factories import aware, make_app, make_user

pytestmark = pytest.mark.django_db
NOW = aware(2026, 11, 20)
TODAY = date(2026, 11, 20)


def test_build_dashboard_returns_application_ids_not_urls():
    user = make_user()
    quiet = make_app(company="Quiet Co", date_applied=date(2026, 11, 1), now=NOW)
    app = make_app(company="Busy Co", date_applied=date(2026, 11, 15), now=NOW)
    Interview.objects.create(application=app, round_name="R1", scheduled_at=aware(2026, 11, 22))
    Reminder.objects.create(owner=user, application=app, title="Ping", due_at=aware(2026, 11, 19))
    Reminder.objects.create(owner=user, title="Standalone", due_at=aware(2026, 11, 20, 18))

    data = build_dashboard(user, today=TODAY, now=NOW)

    assert set(data) == {"greeting", "today_label", "follow_ups_due", "countdown", "kpis",
                         "funnel", "charts", "today"}
    assert set(data["charts"]) == {"weekly", "callback", "breakdown"}
    by_kind = {i["kind"]: i for i in data["today"]}
    assert set(by_kind) == {"overdue", "reminder", "interview", "quiet"}
    assert by_kind["overdue"]["application_id"] == app.pk
    assert by_kind["reminder"]["application_id"] is None
    assert by_kind["interview"]["application_id"] == app.pk
    assert by_kind["quiet"]["application_id"] == quiet.pk
    assert all("url" not in i for i in data["today"])
    assert data["follow_ups_due"] == 2
    json.dumps(data)  # JSON-ready: no dates, dataclasses or lazy objects


def test_dashboard_countdown_uses_iso_dates_and_users_own_settings():
    user = make_user()
    settings_ = HuntSettings.load(user)
    settings_.hunt_start_date = date(2026, 10, 4)
    settings_.resignation_date = date(2026, 10, 17)
    settings_.save()
    HuntSettings.load(make_user("b@example.com"))

    countdown = build_dashboard(user, today=TODAY, now=NOW)["countdown"]

    assert countdown["hunt_start"] == "2026-10-04"
    assert countdown["last_working_day"] == "2027-01-14"
    assert countdown["days_since_hunt"] == 47 and countdown["notice_state"] == "serving"


def test_dashboard_ignores_other_users_records():
    other = make_user("b@example.com")
    make_app(company="Theirs", date_applied=date(2026, 11, 1), now=NOW, owner=other)
    data = build_dashboard(make_user(), today=TODAY, now=NOW)
    assert data["kpis"]["active"] == 0 and data["today"] == []


def test_greeting_variants():
    user = make_user("jane.doe@x.com")
    assert greeting_for(user, aware(2026, 11, 20, 9)) == "Good morning, jane.doe"
    user.first_name = "Jane"
    assert greeting_for(user, aware(2026, 11, 20, 12)) == "Good afternoon, Jane"
    assert greeting_for(user, aware(2026, 11, 20, 17)) == "Good evening, Jane"
