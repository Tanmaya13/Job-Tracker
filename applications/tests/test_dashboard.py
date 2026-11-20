import json
import re
from datetime import date, timedelta

import pytest
from django.utils import timezone

from applications.models import HuntSettings, Interview, Reminder
from applications.tests.factories import make_app
from applications.views.dashboard import build_dashboard_context, greeting_for

pytestmark = pytest.mark.django_db


def test_dashboard_renders_with_empty_database(client, owner):
    r = client.get("/")
    assert r.status_code == 200
    html = r.content.decode()
    assert "Set your start date" in html and "Not resigned yet" in html and "—" in html


def test_dashboard_hero_values(client, owner, monkeypatch):
    s = HuntSettings.load()
    s.hunt_start_date = date(2026, 10, 4)
    s.resignation_date = date(2026, 10, 17)
    s.save()
    monkeypatch.setattr("applications.views.dashboard.timezone.localdate", lambda value=None: date(2026, 11, 20))
    html = client.get("/").content.decode()
    assert "47" in html and "14 Jan 2027" in html and "55" in html and "39 working days" in html


def test_chart_data_embedded(client, owner):
    html = client.get("/").content.decode()
    assert 'id="chart-data"' in html
    data = json.loads(re.search(r'id="chart-data"[^>]*>(.*?)</script>', html, re.S).group(1))
    assert set(data) == {"weekly", "funnel", "callback", "breakdown"}


def test_notice_served_copy(client, owner, monkeypatch):
    s = HuntSettings.load()
    s.resignation_date = date(2026, 1, 1)
    s.save()
    monkeypatch.setattr("applications.views.dashboard.timezone.localdate", lambda value=None: date(2026, 11, 20))
    assert "Notice served" in client.get("/").content.decode()


def test_greeting_variants():
    from django.contrib.auth.models import User
    from datetime import datetime
    from zoneinfo import ZoneInfo

    tz = ZoneInfo("Asia/Kolkata")
    u = User(username="uname", email="jane.doe@x.com", first_name="Jane")
    assert greeting_for(u, datetime(2026, 11, 20, 9, tzinfo=tz)) == "Good morning, Jane"
    u.first_name = ""
    assert greeting_for(u, datetime(2026, 11, 20, 12, tzinfo=tz)) == "Good afternoon, jane.doe"
    assert greeting_for(u, datetime(2026, 11, 20, 17, tzinfo=tz)) == "Good evening, jane.doe"
    u.email = ""
    assert greeting_for(u, datetime(2026, 11, 20, 9, tzinfo=tz)) == "Good morning, uname"


def test_today_items_order_and_content(owner):
    now = timezone.now()
    today = timezone.localdate()
    app = make_app("Zeta", now=now - timedelta(days=30))
    app2 = make_app("Acme", now=now)
    overdue = Reminder.objects.create(title="Old", due_at=now - timedelta(days=2), application=app2)
    due_today = Reminder.objects.create(title="Send docs", due_at=now + timedelta(minutes=1))
    Reminder.objects.create(title="Done", due_at=now, done=True)
    Reminder.objects.create(title="Later", due_at=now + timedelta(days=3))
    Interview.objects.create(application=app2, round_name="Tech", scheduled_at=now + timedelta(days=2))
    Interview.objects.create(application=app2, round_name="Far", scheduled_at=now + timedelta(days=9))
    ctx = build_dashboard_context(owner, today, now)
    kinds = [i["kind"] for i in ctx["today_items"]]
    assert kinds == ["overdue", "reminder", "interview", "quiet"]
    assert ctx["today_items"][0]["title"] == "Old"
    assert ctx["today_items"][0]["url"] == f"/applications/{app2.pk}/"
    assert ctx["today_items"][1]["url"] == "/reminders/"
    assert "Tech" in ctx["today_items"][2]["title"]
    assert ctx["today_items"][3]["url"] == f"/applications/{app.pk}/"
    assert overdue.pk and due_today.pk
    json.dumps(ctx["chart_data"])  # serialisable


def test_quiet_item_shows_day_count(owner):
    now = timezone.now()
    make_app("Globex", now=now - timedelta(days=12))
    ctx = build_dashboard_context(owner, timezone.localdate(), now)
    assert [i["title"] for i in ctx["today_items"]] == ["Quiet 12 days · Globex"]


def test_company_name_is_escaped(client, owner):
    make_app("<script>x</script>", now=timezone.now() - timedelta(days=12))  # quiet, so listed
    html = client.get("/").content.decode()
    assert "<script>x</script>" not in html
    assert "&lt;script&gt;x&lt;/script&gt;" in html


def test_notice_card_uses_override_total(client, owner, monkeypatch):
    s = HuntSettings.load()
    s.resignation_date = date(2026, 11, 1)
    s.last_working_day_override = date(2026, 11, 30)
    s.save()
    monkeypatch.setattr("applications.views.dashboard.timezone.localdate", lambda value=None: date(2026, 11, 20))
    assert "of 30 days" in client.get("/").content.decode()


def test_today_reminder_with_application_links_to_it(owner):
    now = timezone.now()
    app = make_app(now=now)
    Reminder.objects.create(title="Soon", due_at=now + timedelta(minutes=1), application=app)
    ctx = build_dashboard_context(owner, timezone.localdate(now), now)
    item = next(i for i in ctx["today_items"] if i["kind"] == "reminder")
    assert item["url"] == f"/applications/{app.pk}/"
