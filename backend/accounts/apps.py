from django.apps import AppConfig


def on_logged_in(sender, request, user, **kwargs):
    from accounts.services import make_staff_if_admin
    make_staff_if_admin(user)


def on_email_confirmed(sender, request, email_address, **kwargs):
    from accounts.services import make_staff_if_admin
    make_staff_if_admin(email_address.user)


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"

    def ready(self):
        from allauth.account.signals import email_confirmed, user_logged_in

        # An admin email becomes staff only once it is VERIFIED (see make_staff_if_admin), so
        # not at sign-up. Checked when the address is confirmed and at every sign-in (the
        # owner's account is made by `assign_owner` and never "signs up").
        email_confirmed.connect(on_email_confirmed, dispatch_uid="accounts_staff_on_email_confirmed")
        user_logged_in.connect(on_logged_in, dispatch_uid="accounts_staff_on_login")
