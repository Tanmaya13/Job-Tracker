import pytest
from applications.auth import is_email_allowed


def test_is_email_allowed_case_and_whitespace():
    assert is_email_allowed("Owner@Gmail.com ", "owner@gmail.com")
    assert is_email_allowed("b@x.com", " a@x.com , B@x.com ")
    assert not is_email_allowed("intruder@gmail.com", "owner@gmail.com")


def test_empty_allow_list_denies_everyone():
    assert not is_email_allowed("owner@gmail.com", "")
    assert not is_email_allowed(None, "owner@gmail.com")


@pytest.mark.django_db
def test_anonymous_redirected_to_login(client):
    r = client.get("/")
    assert r.status_code == 302 and r["Location"].startswith("/accounts/login/")


@pytest.mark.django_db
def test_login_and_denied_pages_are_public(client):
    assert client.get("/accounts/login/").status_code == 200
    assert client.get("/accounts/denied/").status_code == 200


@pytest.mark.django_db
def test_adapter_blocks_unlisted_email(rf, settings):
    from allauth.core.exceptions import ImmediateHttpResponse
    from applications.auth import AllowListSocialAccountAdapter
    settings.JOBTRACKER_ALLOWED_EMAILS = "owner@gmail.com"

    class Login:  # minimal stand-in for SocialLogin
        user = type("U", (), {"email": "intruder@gmail.com"})()
        email_addresses = []

    with pytest.raises(ImmediateHttpResponse):
        AllowListSocialAccountAdapter().pre_social_login(rf.get("/"), Login())
