from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from applications.forms import ApplicationForm
from applications.models import Contact, HuntSettings, Offer, Resume
from applications.tests.factories import make_app

pytestmark = pytest.mark.django_db


def test_hunt_settings_save(client, owner):
    r = client.post("/settings/", {"hunt_start_date": "2026-10-04", "resignation_date": "2026-10-17", "notice_period_days": 90})
    assert r.status_code == 302 and r["Location"] == "/"
    assert HuntSettings.load().resignation_date == date(2026, 10, 17)


def test_hunt_settings_rejects_bad_notice(client, owner):
    assert client.post("/settings/", {"notice_period_days": 400}).status_code == 200


def test_hunt_settings_get_renders(client, owner):
    assert client.get("/settings/").status_code == 200


def test_offer_compare_highlights_best_total(client, owner):
    Offer.objects.create(application=make_app(company="A"), fixed_ctc=Decimal("24"))
    Offer.objects.create(application=make_app(company="B"), fixed_ctc=Decimal("28"))
    r = client.get("/offers/")
    assert r.context["best_offer_id"] == Offer.objects.get(application__company__name="B").pk


def test_offer_compare_empty(client, owner):
    r = client.get("/offers/")
    assert r.status_code == 200 and r.context["best_offer_id"] is None
    assert "No offers yet" in r.content.decode()


def test_offer_deadline_urgency(client, owner):
    today = timezone.localdate()
    Offer.objects.create(application=make_app(company="Soon"), fixed_ctc=Decimal("10"), decision_deadline=today + timedelta(days=3))
    Offer.objects.create(application=make_app(company="Later"), fixed_ctc=Decimal("10"), decision_deadline=today + timedelta(days=4))
    Offer.objects.create(application=make_app(company="Past"), fixed_ctc=Decimal("10"), decision_deadline=today - timedelta(days=1))
    rows = {o.application.company.name: o for o in client.get("/offers/").context["offers"]}
    assert rows["Soon"].deadline_state == "urgent"
    assert rows["Later"].deadline_state == ""
    assert rows["Past"].deadline_state == "past"


def test_resume_upload_rejects_other_types(client, owner, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    client.post("/settings/resumes/", {"label": "v1", "file": SimpleUploadedFile("cv.PDF", b"PDF")})
    r = client.post("/settings/resumes/", {"label": "bad", "file": SimpleUploadedFile("x.exe", b"MZ")})
    assert r.status_code == 302 and r["Location"] == "/settings/"
    assert list(Resume.objects.values_list("label", flat=True)) == ["v1"]


def test_resume_listed_and_in_application_form(client, owner, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    client.post("/settings/resumes/", {"label": "v1", "file": SimpleUploadedFile("cv.docx", b"D")})
    assert "v1" in client.get("/settings/").content.decode()
    assert Resume.objects.get().pk in [pk for pk, _ in ApplicationForm().fields["resume"].choices if pk != ""]


def test_contact_detail_lists_applications(client, owner):
    c = Contact.objects.create(name="Priya", role="recruiter")
    app = make_app()
    app.contacts.add(c)
    assert "Acme" in client.get(f"/contacts/{c.pk}/").content.decode()


def test_contact_search_and_create_edit(client, owner):
    Contact.objects.create(name="Priya", email="p@x.com")
    Contact.objects.create(name="Ravi", email="r@y.com")
    names = [c.name for c in client.get("/contacts/?q=p@x").context["contacts"]]
    assert names == ["Priya"]
    r = client.post("/contacts/new/", {"name": "Sam", "role": "referrer", "company_name": "Zeta"})
    c = Contact.objects.get(name="Sam")
    assert r.status_code == 302 and c.company.name == "Zeta"
    r = client.post(f"/contacts/{c.pk}/edit/", {"name": "Sam2", "role": "referrer", "company_name": ""})
    c.refresh_from_db()
    assert r.status_code == 302 and c.name == "Sam2" and c.company is None


def test_resume_download_is_attachment(client, owner, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    client.post("/settings/resumes/", {"label": "v1", "file": SimpleUploadedFile("cv.docx", b"DOCBYTES")})
    r = client.get(f"/settings/resumes/{Resume.objects.get().pk}/download/")
    assert r.status_code == 200 and "attachment" in r["Content-Disposition"]
    assert b"".join(r.streaming_content) == b"DOCBYTES"


def test_resume_download_requires_login(client, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    resume = Resume.objects.create(label="v1", file=SimpleUploadedFile("cv.pdf", b"P"))
    r = client.get(f"/settings/resumes/{resume.pk}/download/")
    assert r.status_code == 302 and "/accounts/login/" in r["Location"]


def test_resume_download_missing(client, owner, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    assert client.get("/settings/resumes/999/download/").status_code == 404
    resume = Resume.objects.create(label="gone", file="resumes/nope.pdf")
    assert client.get(f"/settings/resumes/{resume.pk}/download/").status_code == 404


def test_hunt_settings_rejects_zero_notice(client, owner):
    assert client.post("/settings/", {"notice_period_days": 0}).status_code == 200
    assert client.post("/settings/", {"notice_period_days": 1}).status_code == 302


def test_offer_compare_no_best_when_all_zero(client, owner):
    Offer.objects.create(application=make_app(company="A"))
    assert client.get("/offers/").context["best_offer_id"] is None
