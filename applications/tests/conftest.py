import pytest
from django.contrib.auth.models import User


@pytest.fixture
def owner(client):
    user = User.objects.create_user("owner", "owner@gmail.com")
    client.force_login(user)
    return user
