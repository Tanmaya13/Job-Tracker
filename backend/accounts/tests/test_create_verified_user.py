import json

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client

pytestmark = pytest.mark.django_db


def test_create_verified_user_can_sign_in_through_headless_login(capsys):
    call_command("create_verified_user", email="e2e@example.com", password="E2e-pass-12345")
    assert "Ready: e2e@example.com" in capsys.readouterr().out

    response = Client().post(
        "/_allauth/browser/v1/auth/login",
        data=json.dumps({"email": "e2e@example.com", "password": "E2e-pass-12345"}),
        content_type="application/json",
    )
    assert response.status_code == 200


def test_create_verified_user_rerun_updates_password_and_sets_staff():
    call_command("create_verified_user", email="e2e@example.com", password="First-pass-12345")
    call_command("create_verified_user", email="e2e@example.com", password="Second-pass-12345", staff=True)

    User = get_user_model()
    assert User.objects.count() == 1
    user = User.objects.get()
    assert user.check_password("Second-pass-12345")
    assert user.is_staff
    address = EmailAddress.objects.get()
    assert address.user == user
    assert address.verified
    assert address.primary
