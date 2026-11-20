from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from applications.forms import InterviewForm, OfferForm
from applications.models import Application, Contact, Interview, Offer


def _detail(app):
    return redirect(reverse("application_detail", args=[app.pk]))


def interview_create(request, pk):
    app = get_object_or_404(Application.objects.select_related("company"), pk=pk)
    form = InterviewForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.instance.application = app
        form.save()
        return _detail(app)
    return render(request, "applications/interview_form.html", {"form": form, "app": app, "interview": None})


def interview_edit(request, pk):
    interview = get_object_or_404(Interview.objects.select_related("application__company"), pk=pk)
    app = interview.application
    form = InterviewForm(request.POST or None, instance=interview)
    if request.method == "POST" and form.is_valid():
        form.save()
        return _detail(app)
    return render(request, "applications/interview_form.html", {"form": form, "app": app, "interview": interview})


@require_POST
def interview_delete(request, pk):
    interview = get_object_or_404(Interview, pk=pk)
    app = interview.application
    interview.delete()
    return _detail(app)


def offer_edit(request, pk):
    app = get_object_or_404(Application.objects.select_related("company"), pk=pk)
    offer = Offer.objects.filter(application=app).first()
    form = OfferForm(request.POST or None, instance=offer)
    if request.method == "POST" and form.is_valid():
        form.instance.application = app
        form.save()
        return _detail(app)
    return render(request, "applications/offer_form.html", {"form": form, "app": app})


@require_POST
def contact_link(request, pk):
    app = get_object_or_404(Application.objects.select_related("company"), pk=pk)
    contact_id = request.POST.get("contact_id", "").strip()
    new_name = request.POST.get("new_name", "").strip()
    if contact_id:
        contact = Contact.objects.filter(pk=contact_id).first() if contact_id.isascii() and contact_id.isdigit() else None
        if contact is None:
            messages.error(request, "Contact not found.")
            return _detail(app)
    elif new_name:
        role = request.POST.get("new_role", "")
        if role not in Contact.Role.values:
            role = Contact.Role.OTHER
        contact = Contact.objects.create(name=new_name, role=role, company=app.company)
    else:
        messages.error(request, "Choose a contact or enter a new contact name.")
        return _detail(app)
    app.contacts.add(contact)
    return _detail(app)


@require_POST
def contact_unlink(request, pk, contact_pk):
    app = get_object_or_404(Application, pk=pk)
    app.contacts.remove(contact_pk)
    return _detail(app)
