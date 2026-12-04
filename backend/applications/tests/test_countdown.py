from datetime import date

from applications.models import HuntSettings
from applications.services.countdown import compute_countdown

T = date(2026, 11, 20)


def hs(**kw):
    return HuntSettings(notice_period_days=kw.pop("notice", 90), **kw)


def test_serving_notice():
    c = compute_countdown(hs(hunt_start_date=date(2026, 10, 4), resignation_date=date(2026, 10, 17)), None, T)
    assert c.days_since_hunt == 47
    assert c.last_working_day == date(2027, 1, 14)
    assert (c.notice_state, c.days_remaining, c.working_days_remaining, c.progress_pct) == ("serving", 55, 39, 37)


def test_hunt_start_falls_back_to_earliest_application():
    c = compute_countdown(hs(), date(2026, 11, 1), T)
    assert c.hunt_start == date(2026, 11, 1) and c.days_since_hunt == 19


def test_no_start_no_applications():
    c = compute_countdown(hs(), None, T)
    assert c.days_since_hunt is None and c.notice_state == "not_resigned" and c.last_working_day is None
    assert c.progress_pct == 0 and c.days_remaining is None and c.working_days_remaining is None


def test_override_wins():
    c = compute_countdown(hs(resignation_date=date(2026, 10, 17), last_working_day_override=date(2026, 12, 31)), None, T)
    assert c.last_working_day == date(2026, 12, 31) and c.days_remaining == 41


def test_override_only_uses_notice_days_as_total():
    c = compute_countdown(hs(last_working_day_override=date(2027, 1, 14)), None, T)
    assert c.notice_state == "serving" and c.days_remaining == 55
    assert c.progress_pct == 37


def test_future_resignation_progress_zero():
    c = compute_countdown(hs(resignation_date=date(2026, 12, 1)), None, T)
    assert c.notice_state == "serving" and c.progress_pct == 0 and c.days_remaining > 0


def test_served_after_lwd():
    c = compute_countdown(hs(resignation_date=date(2026, 8, 1)), None, T)
    assert c.notice_state == "served" and c.days_remaining is None
    assert c.working_days_remaining is None and c.progress_pct == 100


def test_progress_clamped():
    c = compute_countdown(hs(resignation_date=date(2026, 11, 10), last_working_day_override=date(2026, 11, 5)), None, T)
    assert c.notice_state == "served" and 0 <= c.progress_pct <= 100


def test_future_hunt_start_gives_zero_days():
    c = compute_countdown(hs(hunt_start_date=date(2026, 12, 1)), None, T)
    assert c.days_since_hunt == 0


def test_progress_floor_zero_when_today_before_notice_start():
    c = compute_countdown(
        hs(resignation_date=date(2026, 11, 20), last_working_day_override=date(2026, 12, 31)), None, date(2026, 11, 10)
    )
    assert c.notice_state == "serving" and c.progress_pct == 0


def test_progress_never_exceeds_100():
    c = compute_countdown(hs(resignation_date=date(2026, 11, 1), last_working_day_override=date(2026, 11, 20)), None, date(2026, 11, 20))
    assert c.notice_state == "serving" and c.progress_pct <= 100


def test_total_days_reflects_override_with_resignation():
    c = compute_countdown(hs(resignation_date=date(2026, 11, 1), last_working_day_override=date(2026, 11, 30)), None, date(2026, 11, 10))
    assert c.total_days == 30


def test_total_days_from_notice_period_without_resignation():
    c = compute_countdown(hs(notice=60, last_working_day_override=date(2026, 12, 31)), None, date(2026, 11, 10))
    assert c.total_days == 60
