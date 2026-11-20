from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from applications.forms import HuntSettingsForm, ResumeForm
from applications.models import HuntSettings, Resume


def hunt_settings(request):
    form = HuntSettingsForm(request.POST or None, instance=HuntSettings.load())
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("dashboard")
    return render(
        request,
        "applications/hunt_settings.html",
        {"form": form, "resumes": Resume.objects.order_by("-uploaded_on", "-pk")},
    )


@require_POST
def resume_upload(request):
    form = ResumeForm(request.POST, request.FILES)
    if form.is_valid():
        form.save()
        messages.success(request, "Resume uploaded.")
    else:
        for errors in form.errors.values():
            for err in errors:
                messages.error(request, err)
    return redirect("hunt_settings")
