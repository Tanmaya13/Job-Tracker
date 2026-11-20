import pytest
from applications.models import Application, Company
from applications.tests.factories import make_app
pytestmark = pytest.mark.django_db


def test_quick_add_needs_only_company_and_role(client, owner):
    r = client.post("/applications/quick-add/", {"company_name": "Acme", "role_title": "SDE-2"})
    app = Application.objects.get()
    assert r.status_code == 302 and r["Location"] == f"/applications/{app.pk}/"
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
    assert r["Location"] == f"/applications/{app.pk}/" and app.status == "applied"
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
