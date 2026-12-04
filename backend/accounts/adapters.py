from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.core.exceptions import ValidationError

from accounts.services import is_invited, user_exists_with_email
from jobtracker.constants import INVITE_ONLY_MESSAGE


class InviteOnlyAccountAdapter(DefaultAccountAdapter):
    def clean_email(self, email):
        """Refuse email addresses that are not invited.

        allauth calls this for email sign-up (and also for password reset, adding an email and
        cleaning the addresses Google reports). An address that already belongs to a user is
        let through: that user may keep signing in and resetting their password, and allauth's
        unique-email rule still stops a second account with it. So no path creates a user
        for an uninvited address.
        """
        email = super().clean_email(email)
        if is_invited(email) or user_exists_with_email(email):
            return email
        raise ValidationError(INVITE_ONLY_MESSAGE)


class InviteOnlySocialAccountAdapter(DefaultSocialAccountAdapter):
    def is_open_for_signup(self, request, sociallogin):
        """A Google sign-up is allowed only when Google reports a verified address that is invited.

        allauth asks this before creating any user from a Google sign-in (auto sign-up and the
        sign-up form). Signing in to an existing account does not ask it, so existing users
        (including the owner) keep signing in.
        """
        return any(address.verified and is_invited(address.email) for address in sociallogin.email_addresses)
