from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create a user (or reset the password of the existing one) with a verified primary email, for local logins."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--password", required=True)
        parser.add_argument("--staff", action="store_true", help="Also make the user staff.")

    def handle(self, *args, email, password, staff, **options):
        User = get_user_model()
        email = email.strip().lower()
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            user = User(username=email, email=email)
        user.set_password(password)
        if staff:
            user.is_staff = True
        user.save()

        # Sign-in requires a verified email, so make this one verified and primary.
        EmailAddress.objects.filter(user=user, primary=True).exclude(email__iexact=email).update(primary=False)
        address, _ = EmailAddress.objects.get_or_create(user=user, email__iexact=email, defaults={"email": email})
        address.verified = True
        address.primary = True
        address.save()
        self.stdout.write(f"Ready: {email}")
