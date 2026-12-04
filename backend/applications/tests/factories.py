from datetime import datetime
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model

from applications.models import Company
from applications.services.applications import create_application

LOCAL_TZ = ZoneInfo("Asia/Kolkata")


def aware(y, m, d, h=12):
    return datetime(y, m, d, h, tzinfo=LOCAL_TZ)


def make_user(email="a@example.com"):
    user, _ = get_user_model().objects.get_or_create(username=email, defaults={"email": email})
    return user


def make_app(company="Acme", role="SDE-2", status="applied", date_applied=None, source="other", now=None, owner=None):
    owner = owner or make_user()
    return create_application(
        owner=owner,
        company=Company.find_or_create(owner, company),
        role_title=role,
        status=status,
        date_applied=date_applied,
        source=source,
        now=now,
    )
