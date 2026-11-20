import io
import shutil
import zipfile

import pytest
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.core.management.base import CommandError

from applications.models import Application, Company, HuntSettings, Resume, StatusChange
from applications.services.backup import RestoreRefused, build_backup_zip, restore_backup
from applications.tests.factories import make_app

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


def _wipe(tmp_path):
    for model in (Application, Resume):
        model.objects.all().delete()
    StatusChange.objects.all().delete()
    Company.objects.all().delete()
    shutil.rmtree(tmp_path / "media", ignore_errors=True)


def test_round_trip_includes_resume_files(tmp_path):
    make_app()
    Resume.objects.create(label="v1", file=ContentFile(b"PDF", name="cv.pdf"))
    z = tmp_path / "b.zip"
    z.write_bytes(build_backup_zip())
    _wipe(tmp_path)
    result = restore_backup(z)
    assert Application.objects.count() == 1 and result["files"] == 1
    assert result["objects"] > 0
    assert Resume.objects.get().file.read() == b"PDF"


def test_restore_succeeds_with_only_auto_created_hunt_settings(tmp_path):
    make_app()
    HuntSettings.load()
    z = tmp_path / "b.zip"
    z.write_bytes(build_backup_zip())
    _wipe(tmp_path)
    HuntSettings.load()  # as the dashboard would auto-create
    restore_backup(z)
    assert Application.objects.count() == 1
    assert HuntSettings.objects.count() == 1


def test_restore_refuses_non_empty_database(tmp_path):
    make_app()
    z = tmp_path / "b.zip"
    z.write_bytes(build_backup_zip())
    with pytest.raises(RestoreRefused):
        restore_backup(z)
    assert Application.objects.count() == 1


def test_restore_refuses_when_media_has_files(tmp_path, settings):
    z = tmp_path / "b.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("data.json", "[]")
    (settings.MEDIA_ROOT / "resumes").mkdir(parents=True)
    (settings.MEDIA_ROOT / "resumes" / "x.pdf").write_bytes(b"x")
    with pytest.raises(RestoreRefused):
        restore_backup(z)


def test_restore_rejects_path_traversal(tmp_path):
    z = tmp_path / "evil.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("data.json", "[]")
        f.writestr("media/../../evil.txt", "x")
    with pytest.raises(RestoreRefused):
        restore_backup(z)
    assert not (tmp_path / "evil.txt").exists()


@pytest.mark.parametrize(
    "name",
    ["/abs.txt", "\\abs.txt", "C:/x.txt", "C:evil.txt", "media\\..\\x.txt", "other/file.txt", "media/a/../b"],
)
def test_restore_rejects_bad_member_names(tmp_path, name):
    z = tmp_path / "evil.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("data.json", "[]")
        f.writestr(name, "x")
    with pytest.raises(RestoreRefused):
        restore_backup(z)


def test_restore_rejects_missing_data_json(tmp_path):
    z = tmp_path / "nodata.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("media/a.txt", "x")
    with pytest.raises(RestoreRefused):
        restore_backup(z)


def test_restore_rejects_bad_zip(tmp_path):
    z = tmp_path / "bad.zip"
    z.write_bytes(b"not a zip")
    with pytest.raises(RestoreRefused):
        restore_backup(z)


def test_failed_load_leaves_no_half_state(tmp_path, settings):
    z = tmp_path / "broken.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("data.json", "{not json")
        f.writestr("media/resumes/a.pdf", "x")
    with pytest.raises(Exception):
        restore_backup(z)
    assert not list(settings.MEDIA_ROOT.rglob("*.pdf"))


def test_command_reports_refusal_and_success(tmp_path, capsys):
    make_app()
    z = tmp_path / "b.zip"
    z.write_bytes(build_backup_zip())
    with pytest.raises(CommandError):
        call_command("restore_backup", str(z))
    _wipe(tmp_path)
    call_command("restore_backup", str(z))
    assert "objects" in capsys.readouterr().out


def test_download_endpoint(client, owner):
    r = client.get("/backup/download/")
    assert r["Content-Type"] == "application/zip"
    assert r["Content-Disposition"].startswith('attachment; filename="jobs-tracker-backup-')
    assert zipfile.ZipFile(io.BytesIO(r.content)).namelist()[0] == "data.json"


def test_restore_rejects_foreign_app_rows(tmp_path):
    from django.contrib.auth import get_user_model

    z = tmp_path / "evil.zip"
    payload = '[{"model": "auth.user", "pk": 1, "fields": {"username": "x", "password": "p", "is_superuser": true}}]'
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("data.json", payload)
    with pytest.raises(RestoreRefused):
        restore_backup(z)
    assert not get_user_model().objects.filter(username="x").exists()


@pytest.mark.parametrize("payload", ["{not json", '{"model": "applications.company"}', '["applications.company"]'])
def test_restore_rejects_malformed_data_json(tmp_path, payload):
    z = tmp_path / "bad.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("data.json", payload)
    with pytest.raises(RestoreRefused):
        restore_backup(z)


def test_restore_rejects_duplicate_media_targets(tmp_path):
    z = tmp_path / "dup.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("data.json", "[]")
        f.writestr("media/a.txt", "1")
        f.writestr("media/A.txt", "2")
    with pytest.raises(RestoreRefused):
        restore_backup(z)


@pytest.mark.parametrize("name", ["media//abs.txt", "media/D:x.txt"])
def test_restore_media_guard_rejects_escaping_targets(tmp_path, name):
    z = tmp_path / "evil.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("data.json", "[]")
        f.writestr(name, "x")
    with pytest.raises(RestoreRefused):
        restore_backup(z)


def test_failed_load_cleans_up_and_keeps_settings(tmp_path, settings):
    import json

    make_app()
    data = json.loads(
        zipfile.ZipFile(io.BytesIO(build_backup_zip())).read("data.json")
    )
    data = [d for d in data if d["model"] != "applications.company"]
    assert any(d["model"] == "applications.application" for d in data)
    _wipe(tmp_path)
    HuntSettings.load()
    z = tmp_path / "dangling.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("data.json", json.dumps(data))
        f.writestr("media/resumes/a.pdf", "x")
    with pytest.raises(Exception):
        restore_backup(z)
    assert not [p for p in settings.MEDIA_ROOT.rglob("*") if p.is_file()]
    assert Application.objects.count() == 0
    assert HuntSettings.objects.count() == 1


def test_partial_write_is_cleaned_up(tmp_path, settings, monkeypatch):
    from pathlib import Path

    z = tmp_path / "ok.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("data.json", "[]")
        f.writestr("media/a.pdf", "x")
    real = Path.write_bytes

    def boom(self, data):
        if self.suffix != ".pdf":
            return real(self, data)
        real(self, data[:0])
        raise OSError("disk full")

    monkeypatch.setattr(Path, "write_bytes", boom)
    with pytest.raises(OSError):
        restore_backup(z)
    monkeypatch.undo()
    assert not [p for p in settings.MEDIA_ROOT.rglob("*") if p.is_file()]


def test_download_requires_login(client):
    r = client.get("/backup/download/")
    assert r.status_code == 302 and "login" in r["Location"]
