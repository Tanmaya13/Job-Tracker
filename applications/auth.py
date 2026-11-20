from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.conf import settings
from django.shortcuts import redirect


def is_email_allowed(email, allow_list):
    """True when email appears in the comma-separated allow_list (case-insensitive)."""
    if not email or not allow_list:
        return False
    allowed = {e.strip().lower() for e in allow_list.split(",") if e.strip()}
    return email.strip().lower() in allowed


def _has_allowed_verified_email(sociallogin):
    """True if Google reports a verified address that is on the allow list."""
    return any(
        address.verified
        and is_email_allowed(address.email, settings.JOBTRACKER_ALLOWED_EMAILS)
        for address in sociallogin.email_addresses
    )


class AllowListSocialAccountAdapter(DefaultSocialAccountAdapter):
    def pre_social_login(self, request, sociallogin):
        if not _has_allowed_verified_email(sociallogin):
            raise ImmediateHttpResponse(redirect("access_denied"))

    def is_open_for_signup(self, request, sociallogin):
        return _has_allowed_verified_email(sociallogin)
