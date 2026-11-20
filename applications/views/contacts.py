from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from applications.forms import ContactForm
from applications.models import Contact


def contact_list(request):
    q = request.GET.get("q", "").strip()
    contacts = Contact.objects.select_related("company").order_by("name")
    if q:
        contacts = contacts.filter(
            Q(name__icontains=q) | Q(company__name__icontains=q) | Q(email__icontains=q)
        )
    return render(request, "applications/contact_list.html", {"contacts": contacts, "q": q})


def contact_detail(request, pk):
    contact = get_object_or_404(Contact.objects.select_related("company"), pk=pk)
    apps = contact.application_set.select_related("company")
    return render(request, "applications/contact_detail.html", {"contact": contact, "apps": apps})


def contact_create(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        contact = form.save()
        return redirect(reverse("contact_detail", args=[contact.pk]))
    return render(request, "applications/contact_form.html", {"form": form, "contact": None})


def contact_edit(request, pk):
    contact = get_object_or_404(Contact, pk=pk)
    form = ContactForm(request.POST or None, instance=contact)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect(reverse("contact_detail", args=[contact.pk]))
    return render(request, "applications/contact_form.html", {"form": form, "contact": contact})
