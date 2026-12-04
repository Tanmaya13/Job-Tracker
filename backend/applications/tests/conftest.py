import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient

from applications.tests.factories import make_user


@pytest.fixture
def owner(client):
    user = User.objects.create_user("owner", "owner@gmail.com")
    client.force_login(user)
    return user


@pytest.fixture
def user_a():
    return make_user("a@example.com")


@pytest.fixture
def other_user():
    return make_user("b@example.com")


@pytest.fixture
def api(user_a):
    """API client signed in as user A."""
    client = APIClient()
    client.force_authenticate(user_a)
    return client
