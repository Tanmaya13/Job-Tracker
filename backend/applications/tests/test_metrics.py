import pytest
from datetime import date
from applications.models import Application
from applications.services.applications import change_status
from applications.services import metrics as m
from applications.tests.factories import make_app, make_user, aware
pytestmark = pytest.mark.django_db
NOW = aware(2026, 11, 20)

def _seed():
    a = make_app(company="A", source="referral", date_applied=date(2026,11,2), now=NOW); change_status(a, "screening", now=aware(2026,11,5))
    b = make_app(company="B", source="linkedin", date_applied=date(2026,11,3), now=NOW); change_status(b, "rejected", now=aware(2026,11,10))
    make_app(company="C", source="linkedin", date_applied=date(2026,11,4), now=NOW)                       # no reply
    d = make_app(company="D", source="linkedin", date_applied=date(2026,11,4), now=NOW); change_status(d, "withdrawn", now=aware(2026,11,6))
    e = make_app(company="E", source="referral", status="wishlist", now=NOW); change_status(e, "screening", now=aware(2026,11,12))

def test_rates_none_when_no_applications():
    assert m.response_rate(Application.objects.all()) is None
    assert m.kpis(make_user(), now=NOW)["response_rate"] is None

def test_response_rate_definition():
    _seed()   # applied: A,B,C,E (D withdrawn excluded); responded: A,B,E
    assert m.response_rate(Application.objects.all()) == pytest.approx(75.0)

def test_callback_by_source_excludes_rejections():
    _seed()
    rows = {r["source"]: r for r in m.callback_by_source(Application.objects.all())}
    assert rows["referral"]["rate"] == pytest.approx(100.0)
    assert rows["linkedin"]["rate"] == pytest.approx(0.0) and rows["linkedin"]["applied"] == 2

def test_weekly_applications_groups_by_date_applied():
    _seed()
    weeks = m.weekly_applications(Application.objects.all(), today=date(2026,11,20), weeks=3)
    assert [w["week_start"] for w in weeks] == [date(2026,11,2), date(2026,11,9), date(2026,11,16)]
    assert [w["applied"] for w in weeks] == [4, 1, 0]       # A,B,C,D by date_applied (withdrawn still counts as effort); E skipped Applied and is dated when it advanced
    assert [w["responses"] for w in weeks] == [1, 2, 0]     # A (5 Nov) | B rejected, E screening

def test_funnel_counts_reached_stages():
    _seed()   # funnel counts every app that reached the stage, withdrawn included
    assert [f["count"] for f in m.funnel(Application.objects.all())][:2] == [5, 2]

def test_status_breakdown_counts_current_status():
    _seed()
    rows = {r["key"]: r["count"] for r in m.status_breakdown(Application.objects.all())}
    assert rows == {"in_progress": 3, "interviewing": 0, "accepted": 0, "rejected": 1, "withdrawn": 1, "ghosted": 0}

def test_avg_days_per_stage_excludes_open_stage():
    _seed()
    avg = m.avg_days_per_stage(Application.objects.all())
    assert avg["applied"] == pytest.approx(4.0)   # A 3 days, B 7, D 2
    assert "rejected" not in avg and "withdrawn" not in avg

def test_kpis():
    _seed()
    k = m.kpis(make_user(), now=NOW)
    assert k["active"] == 3 and k["offers"] == 0 and k["next_decision_days"] is None
    assert k["response_rate"] == pytest.approx(75.0)
    assert k["applied_this_week"] == 0


def test_kpis_count_only_the_owners_applications():
    make_app(company="Mine", date_applied=date(2026, 11, 2), now=NOW)
    make_app(company="Theirs", date_applied=date(2026, 11, 2), now=NOW, owner=make_user("b@example.com"))
    make_app(company="Theirs 2", date_applied=date(2026, 11, 2), now=NOW, owner=make_user("b@example.com"))
    assert m.kpis(make_user(), now=NOW)["active"] == 1
    assert m.kpis(make_user("b@example.com"), now=NOW)["active"] == 2
