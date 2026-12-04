import pytest
from datetime import date
from applications.services.applications import (
    change_status, follow_up_suggestion, quiet_applications,
    quiet_applications_with_activity)
from applications.tests.factories import make_app, make_user, aware

pytestmark = pytest.mark.django_db
NOW = aware(2026, 11, 20)

def test_backfilled_application_dated_to_date_applied():
    app = make_app(date_applied=date(2026, 10, 1), now=NOW)
    sc = app.status_changes.get()
    assert sc.from_status == "" and sc.to_status == "applied"
    assert sc.changed_at == aware(2026, 10, 1)

def test_wishlist_application_dated_now_and_no_date_applied():
    app = make_app(status="wishlist", now=NOW)
    assert app.status_changes.get().changed_at == NOW and app.date_applied is None

def test_applied_without_date_gets_today():
    assert make_app(now=NOW).date_applied == date(2026, 11, 20)

def test_change_status_records_history():
    app = make_app(now=NOW)
    sc = change_status(app, "screening", now=aware(2026, 11, 21))
    assert (sc.from_status, sc.to_status) == ("applied", "screening")
    app.refresh_from_db(); assert app.status == "screening"

def test_change_status_same_status_is_noop():
    app = make_app(now=NOW)
    assert change_status(app, "applied", now=NOW) is None
    assert app.status_changes.count() == 1

def test_change_status_rejects_unknown_status():
    with pytest.raises(ValueError):
        change_status(make_app(now=NOW), "hired", now=NOW)

def test_follow_up_suggestion_ten_days_out():
    s = follow_up_suggestion(make_app(company="Globex", now=NOW), now=NOW)
    assert s == {"title": "Follow up · Globex", "due_at": aware(2026, 11, 30)}

def test_quiet_applications_threshold():
    quiet = make_app(company="Old", date_applied=date(2026, 11, 10), now=NOW)   # exactly 10 days
    make_app(company="Fresh", date_applied=date(2026, 11, 15), now=NOW)
    make_app(company="Dead", status="rejected", date_applied=date(2026, 9, 1), now=NOW)
    assert quiet_applications(make_user(), now=NOW) == [quiet]

def test_terminal_status_at_creation_is_dated_to_date_applied():
    app = make_app(status="rejected", date_applied=date(2026, 9, 1), now=NOW)
    assert app.status_changes.get().changed_at == aware(2026, 9, 1)

def test_moving_wishlist_to_applied_sets_date_applied():
    app = make_app(status="wishlist", now=NOW)
    change_status(app, "applied", now=aware(2026, 11, 22))
    app.refresh_from_db()
    assert app.date_applied == date(2026, 11, 22)


def test_quiet_applications_falls_back_to_created_on_without_history():
    from datetime import timedelta
    from applications.models import Application, Company
    app = Application.objects.create(owner=make_user(), company=Company.find_or_create(make_user(), "Raw"), role_title="Dev")
    assert not app.status_changes.exists()
    assert quiet_applications(make_user(), now=app.created_on + timedelta(days=9)) == []
    assert quiet_applications(make_user(), now=app.created_on + timedelta(days=10)) == [app]


def test_future_interview_is_not_activity_but_past_one_is():
    from applications.models import Interview
    app = make_app(date_applied=date(2026, 11, 1), now=NOW)
    Interview.objects.create(application=app, round_name="R1", scheduled_at=aware(2026, 11, 25))
    assert quiet_applications(make_user(), now=NOW) == [app]
    Interview.objects.create(application=app, round_name="R0", scheduled_at=aware(2026, 11, 18))
    assert quiet_applications(make_user(), now=NOW) == []


def test_quiet_applications_oldest_activity_first():
    newer = make_app(company="Newer", date_applied=date(2026, 11, 5), now=NOW)
    older = make_app(company="Older", date_applied=date(2026, 10, 1), now=NOW)
    assert quiet_applications(make_user(), now=NOW) == [older, newer]


def test_quiet_applications_with_activity_returns_last_activity():
    app = make_app(company="Old", date_applied=date(2026, 11, 10), now=NOW)
    activity = app.status_changes.get().changed_at
    assert quiet_applications_with_activity(make_user(), now=NOW) == [(app, activity)]


def test_initial_change_not_in_future_when_applied_today_early():
    now = aware(2026, 11, 20, 9)
    assert make_app(now=now).status_changes.get().changed_at == now
    app = make_app(date_applied=date(2026, 11, 20), now=now)
    assert app.status_changes.get().changed_at == now


def test_initial_change_clamped_for_future_date_applied():
    now = aware(2026, 11, 20, 9)
    app = make_app(date_applied=date(2026, 12, 5), now=now)
    assert app.status_changes.get().changed_at == now


def test_wishlist_with_date_applied_keeps_date_and_dates_change_now():
    now = aware(2026, 11, 20, 9)
    app = make_app(status="wishlist", date_applied=date(2026, 10, 1), now=now)
    assert app.status_changes.get().changed_at == now
    assert app.date_applied == date(2026, 10, 1)


def test_skipping_applied_sets_date_applied():
    app = make_app(status="wishlist", now=NOW)
    change_status(app, "screening", now=NOW)
    app.refresh_from_db()
    assert app.date_applied == date(2026, 11, 20)


def test_wishlist_to_withdrawn_leaves_date_applied_blank():
    app = make_app(status="wishlist", now=NOW)
    change_status(app, "withdrawn", now=NOW)
    app.refresh_from_db()
    assert app.date_applied is None


def test_quiet_applications_only_lists_the_owners():
    mine = make_app(company="Mine", date_applied=date(2026, 11, 1), now=NOW)
    make_app(company="Theirs", date_applied=date(2026, 11, 1), now=NOW, owner=make_user("b@example.com"))
    assert quiet_applications(make_user(), now=NOW) == [mine]
    assert len(quiet_applications_with_activity(make_user("b@example.com"), now=NOW)) == 1
