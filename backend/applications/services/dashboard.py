from dataclasses import asdict
from datetime import date, datetime, timedelta

from django.db.models import Min
from django.utils import timezone
from django.utils.formats import date_format

from applications.models import Application, HuntSettings, Interview, Reminder
from applications.services import metrics
from applications.services.applications import quiet_applications_with_activity
from applications.services.countdown import compute_countdown
from jobtracker.scoping import owned_by

INTERVIEW_WINDOW_DAYS = 7


def greeting_for(user, now: datetime) -> str:
    hour = timezone.localtime(now).hour
    part = "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"
    name = user.first_name or user.email.split("@")[0] or user.username
    return f"Good {part}, {name}"


def _clock(dt: datetime) -> str:
    return timezone.localtime(dt).strftime("%I:%M %p").lstrip("0")


def _today_items(user, now: datetime, today: date) -> list[dict]:
    """What needs attention today. application_id is None for a standalone reminder."""
    items = []
    pending = owned_by(Reminder.objects.filter(done=False), user)
    for r in pending.filter(due_at__lt=now).order_by("due_at"):
        days = (today - timezone.localdate(r.due_at)).days
        label = "overdue today" if days == 0 else f"overdue {days}d"
        items.append({"kind": "overdue", "title": r.title, "when_label": label,
                      "application_id": r.application_id})
    for r in pending.filter(due_at__gte=now).order_by("due_at"):
        if timezone.localdate(r.due_at) == today:
            items.append({"kind": "reminder", "title": r.title, "when_label": _clock(r.due_at),
                          "application_id": r.application_id})
    upcoming = Interview.objects.filter(
        application__owner=user,
        scheduled_at__gte=now, scheduled_at__lt=now + timedelta(days=INTERVIEW_WINDOW_DAYS),
    ).select_related("application__company").order_by("scheduled_at")
    for i in upcoming:
        local = timezone.localtime(i.scheduled_at)
        when = _clock(i.scheduled_at)
        if local.date() != today:
            when = f"{local.strftime('%a')} {when}"
        items.append({"kind": "interview", "title": f"{i.round_name} · {i.application.company.name}",
                      "when_label": when, "application_id": i.application_id})
    for app, activity in quiet_applications_with_activity(user, now=now):
        days = (today - timezone.localdate(activity)).days
        items.append({"kind": "quiet", "title": f"Quiet {days} days · {app.company.name}",
                      "when_label": "nudge?", "application_id": app.pk})
    return items


def _countdown_json(countdown) -> dict:
    data = asdict(countdown)
    for key in ("hunt_start", "last_working_day"):
        if data[key] is not None:
            data[key] = data[key].isoformat()
    return data


def build_dashboard(user, *, today: date, now: datetime) -> dict:
    apps = owned_by(Application.objects.all(), user)
    earliest = apps.aggregate(earliest=Min("date_applied"))["earliest"]
    countdown = compute_countdown(HuntSettings.load(user), earliest, today)
    avg_days = metrics.avg_days_per_stage(apps)
    funnel = [{**row, "avg_days": avg_days.get(row["status"])} for row in metrics.funnel(apps)]
    items = _today_items(user, now, today)
    weekly = [
        {**w, "week_start": w["week_start"].isoformat()}
        for w in metrics.weekly_applications(apps, today=today)
    ]
    return {
        "greeting": greeting_for(user, now),
        "today_label": date_format(today, "l, j M Y"),
        "follow_ups_due": sum(1 for i in items if i["kind"] in ("overdue", "reminder")),
        "countdown": _countdown_json(countdown),
        "kpis": metrics.kpis(user, now=now),
        "funnel": funnel,
        "charts": {
            "weekly": weekly,
            "callback": metrics.callback_by_source(apps),
            "breakdown": metrics.status_breakdown(apps),
        },
        "today": items,
    }
