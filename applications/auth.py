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


def _login_email(sociallogin):
    email = getattr(sociallogin.user, "email", None)
    if not email and sociallogin.email_addresses:
        email = sociallogin.email_addresses[0].email
    return email


class AllowListSocialAccountAdapter(DefaultSocialAccountAdapter):
    def _allowed(self, sociallogin):
        return is_email_allowed(
            _login_email(sociallogin), settings.JOBTRACKER_ALLOWED_EMAILS
        )

    def pre_social_login(self, request, sociallogin):
        if not self._allowed(sociallogin):
            raise ImmediateHttpResponse(redirect("access_denied"))

    def is_open_for_signup(self, request, sociallogin):
        return self._allowed(sociallogin)
