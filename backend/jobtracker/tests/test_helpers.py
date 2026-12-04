import pytest
from django.http import Http404
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from jobtracker.exception_handler import custom_exception_handler


def test_unhandled_error_answers_400_with_reference():
    response = custom_exception_handler(RuntimeError("db secret"), {})
    assert response.status_code == 400
    assert "db secret" not in str(response.data)
    assert "Reference" in response.data["error"]


def test_validation_error_message_names_the_field():
    exc = ValidationError({"role_title": ["This field is required."]})
    response = custom_exception_handler(exc, {})
    assert response.status_code == 400
    assert response.data["message"] == "role_title: This field is required."


def test_404_keeps_status_and_message():
    response = custom_exception_handler(Http404(), {})
    assert response.status_code == 404
    assert response.data["message"] == "Not found."


@pytest.mark.django_db
def test_me_requires_sign_in():
    assert APIClient().get("/api/v1/me").status_code == 401


@pytest.mark.django_db
def test_me_returns_the_user(django_user_model):
    user = django_user_model.objects.create_user("u1", email="jane@example.com", password="x")
    client = APIClient()
    client.force_authenticate(user)
    body = client.get("/api/v1/me").json()
    assert body == {"id": user.id, "email": "jane@example.com", "name": "jane",
                    "is_staff": False, "overdue_reminders": 0}


@pytest.mark.django_db
def test_csrf_sets_cookie():
    response = APIClient().get("/api/v1/csrf")
    assert response.status_code == 200
    assert "csrftoken" in response.cookies


def test_non_field_error_message_has_no_prefix():
    exc = ValidationError({"non_field_errors": ["Dates do not match."]})
    response = custom_exception_handler(exc, {})
    assert response.data["message"] == "Dates do not match."
