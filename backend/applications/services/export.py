"""Download-my-data: one zip with data.json and the user's resume files. Only the user's own rows."""
import io
import json
import os
import zipfile

from django.core.serializers.json import DjangoJSONEncoder
from django.utils import timezone

from applications.models import Application, Company, Contact, HuntSettings, Interview, Offer, Reminder, Resume, StatusChange
from applications.serializers.application import ApplicationReadSerializer
from applications.serializers.company import CompanyReadSerializer
from applications.serializers.contact import ContactReadSerializer
from applications.serializers.hunt import HuntSettingsSerializer
from applications.serializers.interview import InterviewReadSerializer
from applications.serializers.offer import OfferReadSerializer
from applications.serializers.reminder import ReminderReadSerializer
from applications.serializers.resume import ResumeReadSerializer
from jobtracker.scoping import owned_by


def build_user_export(user):
    hunt_settings = owned_by(HuntSettings.objects.all(), user).first()
    apps = owned_by(Application.objects.all(), user).select_related("company", "resume").prefetch_related("contacts")
    # Interviews and offers belong to an application, so they are scoped through it.
    interviews = Interview.objects.filter(application__in=apps).order_by("id")
    offers = Offer.objects.filter(application__in=apps).order_by("id")
    resumes = list(owned_by(Resume.objects.all(), user).order_by("id"))

    data = {
        "exported_on": timezone.now().isoformat(),
        "hunt_settings": HuntSettingsSerializer(hunt_settings).data if hunt_settings else None,
        "companies": CompanyReadSerializer(owned_by(Company.objects.all(), user).order_by("id"), many=True).data,
        "applications": ApplicationReadSerializer(apps.order_by("id"), many=True).data,
        "contacts": ContactReadSerializer(
            owned_by(Contact.objects.all(), user).select_related("company").order_by("id"), many=True).data,
        "reminders": ReminderReadSerializer(
            owned_by(Reminder.objects.all(), user).select_related("application__company").order_by("id"),
            many=True).data,
        "interviews": InterviewReadSerializer(interviews, many=True).data,
        "offers": OfferReadSerializer(offers, many=True).data,
        "status_changes": list(StatusChange.objects.filter(application__in=apps).order_by("id").values(
            "id", "application_id", "from_status", "to_status", "changed_at")),
        # file_name says which resumes/<file name> entry in the zip belongs to the row.
        "resumes": [{**ResumeReadSerializer(resume).data, "file_name": os.path.basename(resume.file.name)}
                    for resume in resumes],
    }

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("data.json", json.dumps(data, cls=DjangoJSONEncoder, indent=2))
        for resume in resumes:
            if not resume.file or not resume.file.storage.exists(resume.file.name):
                continue  # a missing file is skipped; its row is still in data.json
            with resume.file.open("rb") as handle:
                archive.writestr(f"resumes/{os.path.basename(resume.file.name)}", handle.read())
    return buffer.getvalue()
