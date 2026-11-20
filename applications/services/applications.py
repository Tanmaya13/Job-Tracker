from datetime import datetime, time, timedelta

from django.db import transaction
from django.utils import timezone

from applications.constants import FOLLOW_UP_DAYS, QUIET_DAYS
from applications.models import Application, Company, StatusChange
from applications.status import IN_PROGRESS, TERMINAL, Status, rank


def _is_applied_or_later(status):
    r = rank(status)
    return status in TERMINAL or (r is not None and r >= rank(Status.APPLIED))


def create_application(*, company: Company, role_title: str, now: datetime | None = None, **fields) -> Application:
    now = now or timezone.now()
    status = fields.get("status") or Status.APPLIED.value
    fields["status"] = status
    applied_or_later = _is_applied_or_later(status)
    if applied_or_later and not fields.get("date_applied"):
        fields["date_applied"] = timezone.localdate(now)
    elif not applied_or_later:
        fields["date_applied"] = fields.get("date_applied") or None

    date_applied = fields.get("date_applied")
    if applied_or_later and date_applied:
        changed_at = min(timezone.make_aware(datetime.combine(date_applied, time(12))), now)
    else:
        changed_at = now

    with transaction.atomic():
        app = Application.objects.create(company=company, role_title=role_title, **fields)
        StatusChange.objects.create(
            application=app, from_status="", to_status=app.status, changed_at=changed_at
        )
    return app


def change_status(app: Application, new_status: str, *, now: datetime | None = None) -> StatusChange | None:
    if new_status not in Status.values:
        raise ValueError(f"Unknown status: {new_status!r}")
    if new_status == app.status:
        return None
    now = now or timezone.now()
    old_status = app.status
    with transaction.atomic():
        app.status = new_status
        r = rank(new_status)
        if not app.date_applied and r is not None and r >= rank(Status.APPLIED):
            app.date_applied = timezone.localdate(now)
        app.save()
        return StatusChange.objects.create(
            application=app, from_status=old_status, to_status=new_status, changed_at=now
        )


def follow_up_suggestion(app: Application, *, now: datetime) -> dict:
    return {
        "title": f"Follow up · {app.company.name}",
        "due_at": now + timedelta(days=FOLLOW_UP_DAYS),
    }


def last_activity(app: Application, *, now: datetime | None = None) -> datetime:
    now = now or timezone.now()
    candidates = list(app.status_changes.values_list("changed_at", flat=True))
    candidates += app.interviews.filter(scheduled_at__lte=now).values_list("scheduled_at", flat=True)
    candidates += app.reminders.values_list("created_at", flat=True)
    return max(candidates, default=app.created_at)


def quiet_applications_with_activity(*, now: datetime) -> list[tuple[Application, datetime]]:
    """Quiet in-progress applications with their last activity, oldest activity first."""
    cutoff = now - timedelta(days=QUIET_DAYS)
    triples = []
    for app in Application.objects.filter(status__in=IN_PROGRESS).select_related("company"):
        activity = last_activity(app, now=now)
        if activity <= cutoff:
            triples.append((activity, app.pk, app))
    triples.sort(key=lambda t: t[:2])
    return [(app, activity) for activity, _, app in triples]


def quiet_applications(*, now: datetime) -> list[Application]:
    return [app for app, _ in quiet_applications_with_activity(now=now)]
