from datetime import date, datetime, timedelta

from django.db.models import Min
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from applications.models import Application, HuntSettings, Interview, Reminder
from applications.services import metrics
from applications.services.applications import quiet_applications_with_activity
from applications.services.countdown import compute_countdown

INTERVIEW_WINDOW_DAYS = 7


def greeting_for(user, now: datetime) -> str:
    hour = timezone.localtime(now).hour
    part = "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"
    name = user.first_name or user.email.split("@")[0] or user.username
    return f"Good {part}, {name}"


def _app_url(app) -> str:
    return reverse("application_detail", args=[app.pk])


def _today_items(now: datetime, today: date) -> list[dict]:
    items = []
    pending = Reminder.objects.filter(done=False).select_related("application")
    for r in pending.filter(due_at__lt=now).order_by("due_at"):
        days = (today - timezone.localdate(r.due_at)).days
        label = "overdue today" if days == 0 else f"overdue {days}d"
        url = _app_url(r.application) if r.application_id else reverse("reminder_list")
        items.append({"kind": "overdue", "title": r.title, "when_label": label, "url": url})
    for r in pending.filter(due_at__gte=now).order_by("due_at"):
        if timezone.localdate(r.due_at) == today:
            items.append({
                "kind": "reminder", "title": r.title,
                "when_label": timezone.localtime(r.due_at).strftime("%I:%M %p").lstrip("0"),
                "url": _app_url(r.application) if r.application_id else reverse("reminder_list"),
            })
    upcoming = Interview.objects.filter(
        scheduled_at__gte=now, scheduled_at__lt=now + timedelta(days=INTERVIEW_WINDOW_DAYS)
    ).select_related("application__company").order_by("scheduled_at")
    for i in upcoming:
        local = timezone.localtime(i.scheduled_at)
        when = local.strftime("%I:%M %p").lstrip("0")
        if local.date() != today:
            when = f"{local.strftime('%a')} {when}"
        items.append({
            "kind": "interview",
            "title": f"{i.round_name} · {i.application.company.name}",
            "when_label": when,
            "url": _app_url(i.application),
        })
    for app, activity in quiet_applications_with_activity(now=now):
        days = (today - timezone.localdate(activity)).days
        items.append({
            "kind": "quiet",
            "title": f"Quiet {days} days · {app.company.name}",
            "when_label": "nudge?",
            "url": _app_url(app),
        })
    return items


def _chart_data(apps, today: date, funnel: list[dict]) -> dict:
    weekly = [
        {**w, "week_start": w["week_start"].isoformat()}
        for w in metrics.weekly_applications(apps, today=today)
    ]
    return {
        "weekly": weekly,
        "funnel": funnel,
        "callback": metrics.callback_by_source(apps),
        "breakdown": metrics.status_breakdown(apps),
    }


def build_dashboard_context(user, today: date, now: datetime) -> dict:
    apps = Application.objects.all()
    earliest = apps.aggregate(earliest=Min("date_applied"))["earliest"]
    settings_ = HuntSettings.load()
    countdown = compute_countdown(settings_, earliest, today)
    funnel = metrics.funnel(apps)
    avg_days = metrics.avg_days_per_stage(apps)
    funnel_rows = [{**row, "avg_days": avg_days.get(row["status"])} for row in funnel]
    items = _today_items(now, today)
    due = sum(1 for i in items if i["kind"] in ("overdue", "reminder"))
    return {
        "countdown": countdown,
        "hunt_settings": settings_,
        "application_count": apps.count(),
        "kpis": metrics.kpis(now=now),
        "funnel_rows": funnel_rows,
        "today_items": items,
        "greeting": greeting_for(user, now),
        "today_label": date_format(today, "l, j M Y"),
        "follow_ups_due": due,
        "chart_data": _chart_data(apps, today, funnel),
    }


def dashboard(request):
    today = timezone.localdate()
    now = timezone.now()
    return render(request, "applications/dashboard.html", build_dashboard_context(request.user, today, now))
