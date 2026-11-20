from django.db.models import Max
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from applications.models import Application
from applications.services.applications import change_status, follow_up_suggestion
from applications.status import BOARD_COLUMNS, Status

CLOSED_COLUMNS = [
    Status.ACCEPTED.value, Status.REJECTED.value, Status.WITHDRAWN.value, Status.GHOSTED.value,
]


def _days_in_stage(app, today) -> int:
    since = app.last_change_at or app.created_at
    return (today - timezone.localdate(since)).days


def board(request):
    show_closed = request.GET.get("show_closed") == "1"
    source = request.GET.get("source", "")
    priority = request.GET.get("priority", "")
    statuses = list(BOARD_COLUMNS) + (CLOSED_COLUMNS if show_closed else [])

    qs = (
        Application.objects.filter(status__in=statuses)
        .select_related("company")
        .annotate(last_change_at=Max("status_changes__changed_at"))
    )
    if source in Application.Source.values:
        qs = qs.filter(source=source)
    if priority in Application.Priority.values:
        qs = qs.filter(priority=priority)

    today = timezone.localdate()
    by_status = {s: [] for s in statuses}
    for app in qs:
        app.days_in_stage = _days_in_stage(app, today)
        by_status[app.status].append(app)

    columns = [
        {"status": s, "label": Status(s).label, "apps": by_status[s]} for s in statuses
    ]
    return render(request, "applications/board.html", {
        "columns": columns,
        "total": sum(len(c["apps"]) for c in columns),
        "show_closed": show_closed,
        "source": source,
        "priority": priority,
        "sources": Application.Source.choices,
        "priorities": Application.Priority.choices,
    })


@require_POST
def board_move(request):
    try:
        app_id = int(request.POST.get("application_id", ""))
    except ValueError:
        return JsonResponse({"ok": False, "error": "invalid application"}, status=400)
    new_status = request.POST.get("status", "")
    if new_status not in Status.values:
        return JsonResponse({"ok": False, "error": "invalid status"}, status=400)
    app = get_object_or_404(Application.objects.select_related("company"), pk=app_id)

    now = timezone.now()
    change = change_status(app, new_status, now=now)
    if change is None:
        return JsonResponse({"ok": True, "unchanged": True})

    follow_up = None
    if new_status == Status.APPLIED:
        suggestion = follow_up_suggestion(app, now=now)
        follow_up = {"title": suggestion["title"], "due_at": suggestion["due_at"].isoformat()}
    return JsonResponse({"ok": True, "status": new_status, "days_in_stage": 0, "follow_up": follow_up})
