from datetime import datetime

from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from applications.forms import ApplicationForm, QuickAddForm
from applications.models import Application, Company, Contact, StatusChange
from applications.services.applications import change_status, create_application, follow_up_suggestion
from applications.status import Status

SORTS = {
    "company": "company__name",
    "-date_applied": "-date_applied",
    "date_applied": "date_applied",
    "status": "status",
    "-updated_at": "-updated_at",
}

CHIP_GROUPS = {
    "applied": "primary", "screening": "primary",
    "technical": "tertiary", "hr_final": "tertiary", "offer": "tertiary",
    "accepted": "success",
    "rejected": "error", "ghosted": "error",
    "withdrawn": "neutral", "wishlist": "neutral",
}


def _detail_url(app):
    return reverse("application_detail", args=[app.pk])


def _after_create_url(app):
    """Detail URL; offers a follow-up reminder when applied today."""
    url = _detail_url(app)
    if app.status == Status.APPLIED and app.date_applied == timezone.localdate():
        url += "?follow_up=1"
    return url


def application_list(request):
    qs = Application.objects.select_related("company")
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    source = request.GET.get("source", "")
    priority = request.GET.get("priority", "")
    sort = request.GET.get("sort", "")
    if sort not in SORTS:
        sort = "-updated_at"
    if q:
        qs = qs.filter(
            Q(company__name__icontains=q) | Q(role_title__icontains=q) | Q(notes__icontains=q)
        )
    if status in Status.values:
        qs = qs.filter(status=status)
    if source in Application.Source.values:
        qs = qs.filter(source=source)
    if priority in Application.Priority.values:
        qs = qs.filter(priority=priority)
    apps = list(qs.order_by(SORTS[sort], "-pk"))
    for app in apps:
        app.chip = CHIP_GROUPS.get(app.status, "neutral")
    return render(request, "applications/application_list.html", {
        "applications": apps,
        "q": q, "status": status, "source": source, "priority": priority, "sort": sort,
        "statuses": Status.choices,
        "sources": Application.Source.choices,
        "priorities": Application.Priority.choices,
        "sorts": [
            ("-updated_at", "Recently updated"), ("company", "Company"),
            ("-date_applied", "Newest applied"), ("date_applied", "Oldest applied"),
            ("status", "Status"),
        ],
    })


@require_POST
def quick_add(request):
    form = QuickAddForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Company and role are required.")
        return redirect("application_list")
    data = form.cleaned_data
    fields = {"status": data["status"]}
    if data["source"]:
        fields["source"] = data["source"]
    app = create_application(
        company=Company.find_or_create(data["company_name"]),
        role_title=data["role_title"],
        **fields,
    )
    messages.success(request, f"Added {app.role_title} at {app.company.name}.")
    return redirect(_after_create_url(app))


def application_create(request):
    form = ApplicationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        fields = {
            k: v for k, v in form.cleaned_data.items()
            if k not in ("company_name", "role_title")
        }
        app = create_application(
            company=form.resolved_company(), role_title=form.cleaned_data["role_title"], **fields
        )
        return redirect(_after_create_url(app))
    return render(request, "applications/application_form.html", {"form": form, "app": None})


def application_edit(request, pk):
    app = get_object_or_404(Application.objects.select_related("company"), pk=pk)
    form = ApplicationForm(request.POST or None, instance=app, editing=True)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.company = form.resolved_company()
        obj.save()
        return redirect(_detail_url(app))
    return render(request, "applications/application_form.html", {"form": form, "app": app})


@require_POST
def application_delete(request, pk):
    app = get_object_or_404(Application, pk=pk)
    app.delete()
    messages.success(request, "Application deleted.")
    return redirect("application_list")


def _status_label(value):
    try:
        return Status(value).label
    except ValueError:
        return value


def application_detail(request, pk):
    app = get_object_or_404(Application.objects.select_related("company", "resume"), pk=pk)
    timeline = list(app.status_changes.all())
    for sc in timeline:
        sc.from_label = _status_label(sc.from_status) if sc.from_status else ""
        sc.to_label = _status_label(sc.to_status)
    linked = list(app.contacts.all())
    ctx = {
        "app": app,
        "chip": CHIP_GROUPS.get(app.status, "neutral"),
        "statuses": Status.choices,
        "timeline": timeline,
        "interviews": app.interviews.all(),
        "reminders": app.reminders.all(),
        "contacts": linked,
        "available_contacts": Contact.objects.exclude(pk__in=[c.pk for c in linked]).order_by("name"),
        "contact_roles": Contact.Role.choices,
        "offer": getattr(app, "offer", None),
    }
    if request.GET.get("follow_up") == "1":
        suggestion = follow_up_suggestion(app, now=timezone.now())
        ctx["follow_up"] = {
            "title": suggestion["title"],
            "due_at": timezone.localtime(suggestion["due_at"]).strftime("%Y-%m-%dT%H:%M"),
        }
    return render(request, "applications/application_detail.html", ctx)


@require_POST
def application_status(request, pk):
    app = get_object_or_404(Application.objects.select_related("company"), pk=pk)
    new_status = request.POST.get("status", "")
    try:
        change = change_status(app, new_status)
    except ValueError:
        messages.error(request, "Unknown status.")
        return redirect(_detail_url(app))
    url = _detail_url(app)
    if change is not None and new_status == Status.APPLIED:
        url += "?follow_up=1"
    return HttpResponseRedirect(url)


@require_POST
def status_change_edit(request, pk, sc_pk):
    app = get_object_or_404(Application, pk=pk)
    sc = get_object_or_404(StatusChange, pk=sc_pk, application=app)
    try:
        naive = datetime.strptime(request.POST.get("changed_at", ""), "%Y-%m-%dT%H:%M")
    except ValueError:
        messages.error(request, "Invalid date and time.")
        return redirect(_detail_url(app))
    changed_at = timezone.make_aware(naive)
    if changed_at > timezone.now():
        messages.error(request, "A status change cannot be dated in the future.")
        return redirect(_detail_url(app))
    sc.changed_at = changed_at
    sc.save(update_fields=["changed_at"])
    return redirect(_detail_url(app))
