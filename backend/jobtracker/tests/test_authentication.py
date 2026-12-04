import pytest
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


def test_signed_out_gets_401():
    response = APIClient().get("/api/v1/me")
    assert response.status_code == 401
    assert response.json()["message"]


def test_non_staff_gets_403_on_staff_endpoint(django_user_model):
    user = django_user_model.objects.create_user("u1", email="a@example.com", password="x")
    client = APIClient()
    client.force_authenticate(user)
    assert client.post("/api/v1/invite/list", {}, format="json").status_code == 403


def test_allauth_app_client_urls_are_not_served():
    assert APIClient().get("/_allauth/app/v1/auth/session").status_code == 404
    assert APIClient().get("/_allauth/browser/v1/auth/session").status_code in (200, 401)
