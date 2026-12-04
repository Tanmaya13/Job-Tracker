from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from applications.models import Interview, Offer
from applications.tests.factories import make_app

pytestmark = pytest.mark.django_db

WHEN = "2026-12-10T10:00:00+05:30"


def make_offer(app, deadline=None, **money):
    return Offer.objects.create(application=app, decision_deadline=deadline, **money)


def test_create_update_delete_interview(api, user_a):
    app = make_app(owner=user_a)
    response = api.post("/api/v1/interview", {"application_id": app.pk, "round_name": "Round 1",
                                              "scheduled_at": WHEN, "self_rating": 4}, format="json")
    assert response.status_code == 201
    pk = response.json()["data"]["id"]
    assert api.get(f"/api/v1/application/{app.pk}").json()["interviews"][0]["round_name"] == "Round 1"
    updated = api.put(f"/api/v1/interview/{pk}", {"round_name": "Round 2", "scheduled_at": WHEN,
                                                  "outcome": "passed"}, format="json")
    assert updated.json()["data"]["outcome"] == "passed"
    assert api.delete(f"/api/v1/interview/{pk}").status_code == 200
    assert not Interview.objects.exists()


@pytest.mark.parametrize("rating", [0, 6])
def test_self_rating_outside_1_to_5_is_refused(api, user_a, rating):
    app = make_app(owner=user_a)
    response = api.post("/api/v1/interview", {"application_id": app.pk, "round_name": "R",
                                              "scheduled_at": WHEN, "self_rating": rating}, format="json")
    assert response.status_code == 400
    assert not Interview.objects.exists()


def test_second_offer_for_same_application_is_refused(api, user_a):
    app = make_app(owner=user_a)
    assert api.post("/api/v1/offer", {"application_id": app.pk, "fixed_ctc": "10"}, format="json").status_code == 201
    response = api.post("/api/v1/offer", {"application_id": app.pk, "fixed_ctc": "12"}, format="json")
    assert response.status_code == 400
    assert Offer.objects.count() == 1


def test_offer_total_and_detail_nesting(api, user_a):
    app = make_app(owner=user_a)
    response = api.post("/api/v1/offer", {"application_id": app.pk, "fixed_ctc": "10", "variable": "2.5"},
                        format="json")
    assert Decimal(str(response.json()["data"]["total_ctc"])) == Decimal("12.5")
    detail = api.get(f"/api/v1/application/{app.pk}").json()
    assert detail["offer"]["id"] == response.json()["data"]["id"]
    other = make_app(owner=user_a, company="Beta")
    assert api.get(f"/api/v1/application/{other.pk}").json()["offer"] is None


def test_offer_put_ignores_a_changed_application(api, user_a):
    app, other = make_app(owner=user_a), make_app(owner=user_a, company="Beta")
    offer = make_offer(app, fixed_ctc=10)
    response = api.put(f"/api/v1/offer/{offer.pk}", {"application_id": other.pk, "fixed_ctc": "11"}, format="json")
    assert response.status_code == 200
    offer.refresh_from_db()
    assert offer.application_id == app.pk and offer.fixed_ctc == 11


def test_offer_compare_marks_best_and_soon_deadline(api, user_a):
    today = timezone.localdate()
    make_offer(make_app(owner=user_a, company="Low"), deadline=today - timedelta(days=1), fixed_ctc=10)
    make_offer(make_app(owner=user_a, company="Best"), deadline=today + timedelta(days=3), fixed_ctc=20, variable=5)
    make_offer(make_app(owner=user_a, company="Far"), deadline=today + timedelta(days=4), fixed_ctc=15)
    make_offer(make_app(owner=user_a, company="None"))
    rows = {row["company_name"]: row for row in api.get("/api/v1/offer/compare").json()["results"]}
    assert rows["Best"]["is_best"] is True
    assert not any(rows[name]["is_best"] for name in ("Low", "Far", "None"))
    assert rows["Low"]["deadline_state"] == "past"
    assert rows["Best"]["deadline_state"] == "soon"
    assert rows["Far"]["deadline_state"] == "ok"
    assert rows["None"]["deadline_state"] is None
    assert rows["Best"]["role_title"] == "SDE-2" and rows["Best"]["total_ctc"] is not None


def test_offer_compare_marks_no_best_when_all_totals_are_zero(api, user_a):
    make_offer(make_app(owner=user_a))
    assert api.get("/api/v1/offer/compare").json()["results"][0]["is_best"] is False


def test_offer_compare_only_shows_my_offers(api, user_a, other_user):
    make_offer(make_app(owner=other_user), fixed_ctc=99)
    assert api.get("/api/v1/offer/compare").json()["results"] == []


def test_reminder_interview_offer_on_another_users_application_is_refused(api, other_user):
    foreign = make_app(owner=other_user)
    interview = api.post("/api/v1/interview", {"application_id": foreign.pk, "round_name": "R",
                                               "scheduled_at": WHEN}, format="json")
    offer = api.post("/api/v1/offer", {"application_id": foreign.pk, "fixed_ctc": "10"}, format="json")
    for response in (interview, offer):
        assert response.status_code == 400
        assert "Application not found." in response.json()["message"]
    assert not Interview.objects.exists() and not Offer.objects.exists()


def test_other_users_contact_reminder_interview_offer_are_404(api, other_user):
    app = make_app(owner=other_user)
    interview = Interview.objects.create(application=app, round_name="R", scheduled_at=timezone.now())
    offer = make_offer(app, fixed_ctc=10)
    assert api.get(f"/api/v1/interview/{interview.pk}").status_code == 404
    assert api.delete(f"/api/v1/interview/{interview.pk}").status_code == 404
    assert api.get(f"/api/v1/offer/{offer.pk}").status_code == 404
    assert api.delete(f"/api/v1/offer/{offer.pk}").status_code == 404
    assert Interview.objects.exists() and Offer.objects.exists()
