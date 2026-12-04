import pytest

from applications.models import Contact
from applications.tests.factories import make_app

pytestmark = pytest.mark.django_db


def test_dashboard_shape_has_countdown_kpis_charts_today(api, user_a):
    make_app(owner=user_a)
    body = api.get("/api/v1/dashboard").json()
    for key in ("greeting", "countdown", "kpis", "funnel", "charts", "today"):
        assert key in body
    assert set(body["charts"]) == {"weekly", "callback", "breakdown"}


def search(api, q):
    return api.post("/api/v1/search", {"q": q}, format="json")


def test_search_finds_my_application_by_role_and_never_other_users(api, user_a, other_user):
    mine = make_app(owner=user_a, company="ACME Test Ltd", role="Platform Engineer")
    make_app(owner=other_user, company="Other Co", role="Platform Engineer")
    results = search(api, "platform").json()["results"]
    assert results == [{"type": "application", "id": mine.pk, "title": "ACME Test Ltd · Platform Engineer",
                        "subtitle": "Applied"}]


def test_search_finds_contacts_after_applications(api, user_a, other_user):
    app = make_app(owner=user_a, company="Zed Test Ltd", role="Zed Dev")
    contact = Contact.objects.create(owner=user_a, name="Zed Recruiter", role="recruiter")
    Contact.objects.create(owner=other_user, name="Zed Theirs")
    results = search(api, "zed").json()["results"]
    assert [(r["type"], r["id"]) for r in results] == [("application", app.pk), ("contact", contact.pk)]
    assert results[1]["title"] == "Zed Recruiter"
    assert results[1]["subtitle"] == "Recruiter"


def test_search_needs_two_characters_and_caps_at_ten_each(api, user_a):
    make_app(owner=user_a)
    assert search(api, " a ").json() == {"results": []}
    for i in range(12):
        Contact.objects.create(owner=user_a, name=f"Pat {i}")
        make_app(owner=user_a, company=f"Pat Co {i}")
    results = search(api, "pat").json()["results"]
    assert len([r for r in results if r["type"] == "application"]) == 10
    assert len([r for r in results if r["type"] == "contact"]) == 10
