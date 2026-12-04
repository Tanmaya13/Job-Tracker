import logging

from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.core.mail import send_mail
from django.db import transaction

from accounts.models import Invite
from applications.models import Application, Resume
from jobtracker.constants import INVITE_NOTICE_SUBJECT
from jobtracker.scoping import owned_by

logger = logging.getLogger("JobTracker")


def normalise_email(email):
    """One spelling for comparing emails: no surrounding spaces, lower case."""
    return (email or "").strip().lower()


def admin_emails():
    """Emails in JOBTRACKER_ADMIN_EMAILS (comma-separated). They need no invite and become staff."""
    return {normalise_email(email) for email in settings.JOBTRACKER_ADMIN_EMAILS.split(",") if email.strip()}


def is_invited(email):
    email = normalise_email(email)
    if not email:
        return False
    return email in admin_emails() or Invite.objects.filter(email=email).exists()


def user_exists_with_email(email):
    return get_user_model().objects.filter(email__iexact=normalise_email(email)).exists()


def make_staff_if_admin(user):
    """Make the user staff when one of their VERIFIED email addresses is an admin email.

    Only a verified address counts: anyone can type an admin email at sign-up, and allauth's
    backend lets an unverified user sign in to /admin/ by email and password. Proving they
    own the address (verification link, or Google reporting it verified) is what grants staff.
    """
    if user.is_staff:
        return
    admins = admin_emails()
    verified = EmailAddress.objects.filter(user=user, verified=True)
    if any(normalise_email(address.email) in admins for address in verified):
        user.is_staff = True
        user.save(update_fields=["is_staff"])
        logger.info("User %s made staff (verified admin email)", user.pk)


def send_invite_notice(invite):
    """One plain-text mail with the sign-up link. It must never contain anyone's job data."""
    body = (
        "Hello,\n\n"
        "You have been invited to Jobs Tracker.\n"
        f"Create your account with this email address here: {settings.FRONTEND_URL}/sign-up\n\n"
        "If you did not expect this, you can ignore this email.\n"
    )
    send_mail(INVITE_NOTICE_SUBJECT, body, settings.DEFAULT_FROM_EMAIL, [invite.email])


def delete_account(user):
    """Delete the user (CASCADE removes every row they own), then their resume files."""
    user_id = user.pk
    file_names = [resume.file.name for resume in owned_by(Resume.objects.all(), user) if resume.file]
    with transaction.atomic():
        # Applications first: Application.company is PROTECT, which would otherwise stop the
        # cascade from the user to their companies.
        owned_by(Application.objects.all(), user).delete()
        user.delete()
    # Files go only after the rows are really gone: if the delete failed, nothing is lost.
    for name in file_names:
        default_storage.delete(name)
    logger.info("Account %s deleted by its owner", user_id)
