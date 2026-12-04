import pytest

from applications.models import Company
from applications.tests.factories import make_app

pytestmark = pytest.mark.django_db


def test_company_crud_and_search(api, user_a):
    created = api.post("/api/v1/company", {"name": "ACME Test Ltd", "website": "https://acme.example.com"}, format="json")
    assert created.status_code == 201
    pk = created.json()["data"]["id"]
    assert Company.objects.get(pk=pk).owner == user_a
    Company.objects.create(owner=user_a, name="Other Co")

    found = api.post("/api/v1/company/list", {"search": "acme"}, format="json").json()
    assert [r["name"] for r in found["results"]] == ["ACME Test Ltd"]
    assert api.get(f"/api/v1/company/{pk}").json()["name"] == "ACME Test Ltd"
    updated = api.put(f"/api/v1/company/{pk}", {"name": "ACME Renamed", "notes": "n"}, format="json")
    assert updated.status_code == 200 and updated.json()["data"]["name"] == "ACME Renamed"
    assert api.delete(f"/api/v1/company/{pk}").status_code == 200
    assert not Company.objects.filter(pk=pk).exists()


def test_duplicate_company_name_is_refused(api, user_a):
    Company.objects.create(owner=user_a, name="ACME Test Ltd")
    response = api.post("/api/v1/company", {"name": "acme test ltd"}, format="json")
    assert response.status_code == 400


def test_company_in_use_cannot_be_deleted(api, user_a):
    app = make_app(owner=user_a)
    response = api.delete(f"/api/v1/company/{app.company_id}")
    assert response.status_code == 400
    assert response.json()["message"] == "This company has applications, so it cannot be deleted."
    assert Company.objects.filter(pk=app.company_id).exists()


def test_other_users_company_is_404_and_not_listed(api, other_user):
    theirs = Company.objects.create(owner=other_user, name="Theirs")
    url = f"/api/v1/company/{theirs.pk}"
    assert api.get(url).status_code == 404
    assert api.put(url, {"name": "X"}, format="json").status_code == 404
    assert api.delete(url).status_code == 404
    assert api.post("/api/v1/company/list", {}, format="json").json()["count"] == 0
