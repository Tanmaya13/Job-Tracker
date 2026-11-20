from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from applications.forms import ReminderForm
from applications.models import Reminder


def _safe_next(request, fallback):
    target = request.POST.get("next", "")
    if target and url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return target
    return fallback


def _wants_json(request):
    return "application/json" in request.headers.get("Accept", "")


@require_POST
def reminder_create(request):
    form = ReminderForm(request.POST)
    if not form.is_valid():
        if _wants_json(request):
            return JsonResponse({"ok": False, "errors": form.errors.get_json_data()}, status=400)
        messages.error(request, "Could not add the reminder: a title and a valid due date are required.")
        raw_app = request.POST.get("application", "")
        fallback = reverse("application_detail", args=[raw_app]) if raw_app.isascii() and raw_app.isdigit() else reverse("reminder_list")
        return redirect(_safe_next(request, fallback))
    reminder = form.save()
    if _wants_json(request):
        return JsonResponse({"ok": True, "id": reminder.pk})
    if reminder.application_id:
        fallback = reverse("application_detail", args=[reminder.application_id])
    else:
        fallback = reverse("reminder_list")
    return redirect(_safe_next(request, fallback))


def reminder_list(request):
    now = timezone.now()
    pending = Reminder.objects.filter(done=False).select_related("application__company")
    done = Reminder.objects.filter(done=True).select_related("application__company")
    overdue = pending.filter(due_at__lt=now)
    upcoming = pending.filter(due_at__gte=now)
    recent_done = done.order_by("-due_at")[:50]
    return render(request, "applications/reminder_list.html", {
        "overdue": overdue,
        "upcoming": upcoming,
        "done": recent_done,
        "groups": [("Overdue", overdue), ("Upcoming", upcoming), ("Done", recent_done)],
    })


@require_POST
def reminder_toggle(request, pk):
    reminder = get_object_or_404(Reminder, pk=pk)
    reminder.done = not reminder.done
    reminder.save(update_fields=["done"])
    return redirect(_safe_next(request, reverse("reminder_list")))
