import pytest
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile

from applications.models import HuntSettings, Resume

pytestmark = pytest.mark.django_db


def upload(api, name="cv.pdf", label="Main CV"):
    file = SimpleUploadedFile(name, b"%PDF fake", content_type="application/pdf")
    return api.post("/api/v1/resume", {"label": label, "file": file}, format="multipart")


def test_hunt_settings_get_and_put(api, user_a):
    assert api.get("/api/v1/hunt-settings").json()["notice_period_days"] == 90
    body = {"hunt_start_date": "2026-01-05", "resignation_date": None, "notice_period_days": 60,
            "last_working_day_override": None}
    response = api.put("/api/v1/hunt-settings", body, format="json")
    assert response.status_code == 200
    assert response.json()["data"]["notice_period_days"] == 60
    assert HuntSettings.load(user_a).hunt_start_date.isoformat() == "2026-01-05"


def test_notice_period_below_1_is_refused(api):
    response = api.put("/api/v1/hunt-settings", {"notice_period_days": 0}, format="json")
    assert response.status_code == 400
    assert "notice_period_days" in response.json()["error"]


def test_resume_with_exe_extension_is_refused(api):
    response = upload(api, name="virus.exe")
    assert response.status_code == 400
    assert "Resume must be a .pdf, .doc or .docx file." in str(response.json())
    assert Resume.objects.count() == 0


def test_resume_extension_check_ignores_case(api):
    assert upload(api, name="CV.PDF").status_code == 201


def test_resume_is_stored_under_the_owners_folder(api, user_a):
    response = upload(api)
    assert response.status_code == 201
    resume = Resume.objects.get(pk=response.json()["data"]["id"])
    assert resume.owner == user_a
    assert resume.file.name.startswith(f"resumes/{user_a.pk}/")


def test_resume_download_is_an_attachment(api):
    resume_id = upload(api).json()["data"]["id"]
    response = api.get(f"/api/v1/resume/{resume_id}/download")
    assert response.status_code == 200
    assert response["Content-Disposition"].startswith("attachment")
    assert "cv" in response["Content-Disposition"]
    assert b"".join(response.streaming_content) == b"%PDF fake"


def test_other_users_resume_download_is_404(api, other_user):
    resume = Resume.objects.create(owner=other_user, label="Theirs",
                                   file=SimpleUploadedFile("t.pdf", b"x"))
    assert api.get(f"/api/v1/resume/{resume.pk}/download").status_code == 404
    assert api.get(f"/api/v1/resume/{resume.pk}").status_code == 404


def test_resume_list_is_scoped_and_filters_by_label(api, other_user):
    upload(api, label="Backend CV")
    upload(api, name="b.pdf", label="Data CV")
    Resume.objects.create(owner=other_user, label="Backend theirs", file=SimpleUploadedFile("t.pdf", b"x"))
    body = api.post("/api/v1/resume/list", {"label": "backend"}, format="json").json()
    assert [row["label"] for row in body["results"]] == ["Backend CV"]


def test_rename_and_delete_resume_removes_the_file(api):
    resume_id = upload(api).json()["data"]["id"]
    assert api.put(f"/api/v1/resume/{resume_id}", {"label": "New"}, format="json").json()["data"]["label"] == "New"
    name = Resume.objects.get(pk=resume_id).file.name
    assert default_storage.exists(name)
    assert api.delete(f"/api/v1/resume/{resume_id}").status_code == 200
    assert not Resume.objects.exists()
    assert not default_storage.exists(name)
