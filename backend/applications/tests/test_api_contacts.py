import pytest

from applications.models import Company, Contact
from applications.tests.factories import make_app

pytestmark = pytest.mark.django_db


def test_create_contact_with_company_name_and_list_search(api, user_a):
    response = api.post("/api/v1/contact", {"name": "Test Recruiter", "role": "recruiter",
                                            "company_name": "ACME Test Ltd"}, format="json")
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["company"]["name"] == "ACME Test Ltd"
    assert Contact.objects.get(pk=data["id"]).owner == user_a
    api.post("/api/v1/contact", {"name": "Someone Else"}, format="json")
    found = api.post("/api/v1/contact/list", {"search": "acme"}, format="json").json()
    assert [row["name"] for row in found["results"]] == ["Test Recruiter"]


def test_blank_company_name_clears_company(api, user_a):
    contact = Contact.objects.create(owner=user_a, name="X", company=Company.find_or_create(user_a, "ACME Test Ltd"))
    response = api.put(f"/api/v1/contact/{contact.pk}", {"name": "X", "company_name": ""}, format="json")
    assert response.status_code == 200
    assert response.json()["data"]["company"] is None


def test_contact_detail_lists_applications(api, user_a):
    app = make_app(owner=user_a)
    contact = Contact.objects.create(owner=user_a, name="X")
    app.contacts.add(contact)
    body = api.get(f"/api/v1/contact/{contact.pk}").json()
    assert body["applications"] == [{"id": app.pk, "company_name": "Acme", "role_title": "SDE-2", "status": "applied"}]


def test_link_and_unlink_contact(api, user_a):
    app = make_app(owner=user_a)
    contact = Contact.objects.create(owner=user_a, name="X")
    assert api.post(f"/api/v1/application/{app.pk}/contact/{contact.pk}").status_code == 200
    assert list(app.contacts.all()) == [contact]
    assert api.delete(f"/api/v1/application/{app.pk}/contact/{contact.pk}").status_code == 200
    assert app.contacts.count() == 0


def test_linking_another_users_contact_is_404(api, user_a, other_user):
    app = make_app(owner=user_a)
    foreign = Contact.objects.create(owner=other_user, name="Theirs")
    assert api.post(f"/api/v1/application/{app.pk}/contact/{foreign.pk}").status_code == 404
    assert app.contacts.count() == 0
    foreign_app = make_app(owner=other_user)
    mine = Contact.objects.create(owner=user_a, name="Mine")
    assert api.post(f"/api/v1/application/{foreign_app.pk}/contact/{mine.pk}").status_code == 404


def test_delete_contact(api, user_a):
    contact = Contact.objects.create(owner=user_a, name="X")
    assert api.delete(f"/api/v1/contact/{contact.pk}").status_code == 200
    assert not Contact.objects.exists()


def test_other_users_contact_is_404(api, other_user):
    contact = Contact.objects.create(owner=other_user, name="Theirs")
    assert api.get(f"/api/v1/contact/{contact.pk}").status_code == 404
    assert api.put(f"/api/v1/contact/{contact.pk}", {"name": "x"}, format="json").status_code == 404
    assert api.delete(f"/api/v1/contact/{contact.pk}").status_code == 404
    assert api.post("/api/v1/contact/list", {}, format="json").json()["count"] == 0
