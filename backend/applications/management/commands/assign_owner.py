from pathlib import Path

from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from applications.models import Application, Company, Contact, HuntSettings, Reminder, Resume

OWNED_MODELS = (HuntSettings, Company, Application, Contact, Reminder, Resume)


class Command(BaseCommand):
    help = "Give every v1 row that has no owner to the user with this email (created if missing)."

    def add_arguments(self, parser):
        parser.add_argument("email")

    def handle(self, *args, email, **options):
        User = get_user_model()
        moves = []  # (old path, new path) of resume files, moved only after the database commit
        with transaction.atomic():
            user, created = self.find_or_create_user(User, email)
            self.stdout.write(f"{'Created' if created else 'Found'} user {email} (id {user.pk})")
            self.refuse_company_name_clash(user)
            self.mark_email_verified(user, user.email or email)
            self.drop_auto_created_hunt_settings(user)
            for model in OWNED_MODELS:
                if model is Resume:
                    count = self.claim_resumes(user, moves)
                else:
                    count = model.objects.filter(owner__isnull=True).update(owner=user)
                self.stdout.write(f"{model.__name__}: {count} rows assigned")
        for old_path, new_path in moves:
            new_path.parent.mkdir(parents=True, exist_ok=True)
            old_path.rename(new_path)

    def find_or_create_user(self, User, email):
        """Find the owner's existing account by email; create one only when there is none.

        In v1 the owner signed in with Google, so their user already exists with a generated
        username. Looking only by username would create a second, empty account.
        """
        email = email.strip()
        user_ids = set(EmailAddress.objects.filter(email__iexact=email).values_list("user_id", flat=True))
        user_ids |= set(User.objects.filter(email__iexact=email).values_list("pk", flat=True))
        if len(user_ids) > 1:
            raise CommandError(f"{len(user_ids)} users share the email {email}. Nothing was changed.")
        if user_ids:
            return User.objects.get(pk=user_ids.pop()), False
        return User.objects.create(username=email, email=email), True

    def refuse_company_name_clash(self, user):
        """Stop before changing anything when an unowned company has the name of one the user already owns."""
        own_names = {name.lower() for name in Company.objects.filter(owner=user).values_list("name", flat=True)}
        clashes = [name for name in Company.objects.filter(owner__isnull=True).values_list("name", flat=True)
                   if name.lower() in own_names]
        if clashes:
            raise CommandError(
                f"These companies exist both without an owner and for {user.email}: {', '.join(clashes)}. "
                "Rename or merge them, then run this again. Nothing was changed.")

    def drop_auto_created_hunt_settings(self, user):
        """The v1 settings row holds the real values: drop the empty row made for the user so it can be claimed."""
        if HuntSettings.objects.filter(owner__isnull=True).exists():
            HuntSettings.objects.filter(owner=user).delete()

    def mark_email_verified(self, user, email):
        """Give the owner a verified primary email address.

        Sign-in requires a verified email (ACCOUNT_EMAIL_VERIFICATION = "mandatory"). The owner
        runs this command themselves, so their address is trusted; without this their first
        sign-in would stop at "verify your email".
        """
        email = email.strip().lower()
        address = EmailAddress.objects.filter(user=user, email__iexact=email).first()
        if address is None:
            has_primary = EmailAddress.objects.filter(user=user, primary=True).exists()
            address = EmailAddress.objects.create(user=user, email=email, verified=True, primary=not has_primary)
        elif not address.verified:
            address.verified = True
            address.save(update_fields=["verified"])
        self.stdout.write(f"Email {address.email} marked verified")

    def claim_resumes(self, user, moves):
        """Claim unowned resumes and collect each file move. A resume whose target file exists is left unclaimed."""
        claimed = 0
        for resume in Resume.objects.filter(owner__isnull=True):
            old_path = Path(settings.MEDIA_ROOT) / resume.file.name
            new_name = f"resumes/{user.pk}/{Path(resume.file.name).name}"
            new_path = Path(settings.MEDIA_ROOT) / new_name
            if old_path.exists():
                if new_path.exists():
                    self.stdout.write(f"WARNING: {new_name} already exists, resume {resume.pk} skipped")
                    continue
                moves.append((old_path, new_path))
            resume.owner = user
            resume.file.name = new_name
            resume.save()
            claimed += 1
        return claimed
