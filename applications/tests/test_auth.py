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


def _login(*addresses):
    """Minimal stand-in for SocialLogin; addresses are (email, verified) pairs."""
    addrs = [type("A", (), {"email": e, "verified": v})() for e, v in addresses]
    return type("Login", (), {"email_addresses": addrs})()


@pytest.fixture
def adapter(settings):
    from applications.auth import AllowListSocialAccountAdapter
    settings.JOBTRACKER_ALLOWED_EMAILS = "owner@gmail.com"
    return AllowListSocialAccountAdapter()


def test_adapter_blocks_unlisted_email(rf, adapter):
    from allauth.core.exceptions import ImmediateHttpResponse
    login = _login(("intruder@gmail.com", True))
    with pytest.raises(ImmediateHttpResponse):
        adapter.pre_social_login(rf.get("/"), login)
    assert not adapter.is_open_for_signup(rf.get("/"), login)


def test_adapter_allows_verified_listed_email(rf, adapter):
    login = _login(("Owner@Gmail.com", True))
    adapter.pre_social_login(rf.get("/"), login)  # must not raise
    assert adapter.is_open_for_signup(rf.get("/"), login)


def test_adapter_blocks_unverified_listed_email(rf, adapter):
    from allauth.core.exceptions import ImmediateHttpResponse
    login = _login(("owner@gmail.com", False))
    with pytest.raises(ImmediateHttpResponse):
        adapter.pre_social_login(rf.get("/"), login)
    assert not adapter.is_open_for_signup(rf.get("/"), login)


def test_adapter_blocks_when_no_addresses(rf, adapter):
    from allauth.core.exceptions import ImmediateHttpResponse
    login = _login()
    with pytest.raises(ImmediateHttpResponse):
        adapter.pre_social_login(rf.get("/"), login)
    assert not adapter.is_open_for_signup(rf.get("/"), login)
