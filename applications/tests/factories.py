from datetime import datetime
from zoneinfo import ZoneInfo

from applications.models import Company
from applications.services.applications import create_application

LOCAL_TZ = ZoneInfo("Asia/Kolkata")


def aware(y, m, d, h=12):
    return datetime(y, m, d, h, tzinfo=LOCAL_TZ)


def make_app(company="Acme", role="SDE-2", status="applied", date_applied=None, source="other", now=None):
    return create_application(
        company=Company.find_or_create(company),
        role_title=role,
        status=status,
        date_applied=date_applied,
        source=source,
        now=now,
    )
