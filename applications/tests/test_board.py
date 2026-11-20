import pytest
from applications.tests.factories import make_app

pytestmark = pytest.mark.django_db


def test_board_columns_and_hidden_closed(client, owner):
    make_app(company="Live"); make_app(company="Gone", status="rejected")
    cols = client.get("/board/").context["columns"]
    assert [c["status"] for c in cols] == ["wishlist", "applied", "screening", "technical", "hr_final", "offer"]
    assert "Gone" not in client.get("/board/").content.decode()
    assert "Gone" in client.get("/board/?show_closed=1").content.decode()


def test_show_closed_adds_columns_in_order(client, owner):
    cols = client.get("/board/?show_closed=1").context["columns"]
    assert [c["status"] for c in cols][6:] == ["accepted", "rejected", "withdrawn", "ghosted"]


def test_filters_by_source_and_priority(client, owner):
    make_app(company="FromNaukri", source="naukri")
    make_app(company="FromLinkedin", source="linkedin")
    html = client.get("/board/?source=naukri").content.decode()
    assert "FromNaukri" in html and "FromLinkedin" not in html


def test_days_in_stage_uses_last_status_change(client, owner):
    from django.utils import timezone
    from datetime import timedelta
    make_app(status="applied", now=timezone.now() - timedelta(days=5))
    cols = client.get("/board/").context["columns"]
    applied = next(c for c in cols if c["status"] == "applied")
    assert applied["apps"][0].days_in_stage == 5


def test_move_changes_status(client, owner):
    app = make_app()
    r = client.post("/board/move/", {"application_id": app.pk, "status": "screening"})
    assert r.json()["ok"] and r.json()["follow_up"] is None
    assert r.json()["days_in_stage"] == 0
    assert app.status_changes.count() == 2


def test_move_to_applied_suggests_follow_up(client, owner):
    app = make_app(status="wishlist")
    fu = client.post("/board/move/", {"application_id": app.pk, "status": "applied"}).json()["follow_up"]
    assert fu["title"].startswith("Follow up")
    assert "T" in fu["due_at"]


def test_move_same_status_unchanged(client, owner):
    app = make_app()
    assert client.post("/board/move/", {"application_id": app.pk, "status": "applied"}).json().get("unchanged")
    assert app.status_changes.count() == 1


def test_move_invalid_status_returns_400(client, owner):
    r = client.post("/board/move/", {"application_id": make_app().pk, "status": "hired"})
    assert r.status_code == 400 and r.json() == {"ok": False, "error": "invalid status"}


def test_move_missing_application_returns_404(client, owner):
    assert client.post("/board/move/", {"application_id": 999, "status": "applied"}).status_code == 404


def test_move_bad_application_id_returns_400(client, owner):
    assert client.post("/board/move/", {"application_id": "abc", "status": "applied"}).status_code == 400


def test_move_rejects_get(client, owner):
    assert client.get("/board/move/").status_code == 405
