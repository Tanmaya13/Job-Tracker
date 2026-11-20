import io
import json
import re
import tempfile
import zipfile
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.management import call_command
from django.db import transaction

from applications.models import HuntSettings

DATA_NAME = "data.json"
MEDIA_PREFIX = "media/"


class RestoreRefused(Exception):
    pass


def _media_root() -> Path:
    return Path(settings.MEDIA_ROOT)


def build_backup_zip() -> bytes:
    buffer = io.StringIO()
    call_command("dumpdata", "applications", natural_foreign=True, indent=2, stdout=buffer)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(DATA_NAME, buffer.getvalue())
        root = _media_root()
        if root.exists():
            for path in sorted(root.rglob("*")):
                if path.is_file():
                    zf.write(path, MEDIA_PREFIX + path.relative_to(root).as_posix())
    return out.getvalue()


def _validate_names(names: list[str]) -> None:
    for name in names:
        if name.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", name):
            raise RestoreRefused(f"Unsafe absolute path in backup: {name!r}")
        if ".." in re.split(r"[/\\]", name):
            raise RestoreRefused(f"Unsafe path in backup: {name!r}")
        if name != DATA_NAME and not name.startswith(MEDIA_PREFIX):
            raise RestoreRefused(f"Unexpected entry in backup: {name!r}")
    if DATA_NAME not in names:
        raise RestoreRefused("Backup has no data.json")


def _parse_data(raw: bytes) -> list:
    try:
        data = json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        raise RestoreRefused("data.json is not valid JSON.") from exc
    if not isinstance(data, list):
        raise RestoreRefused("data.json must be a list of objects.")
    for item in data:
        model = item.get("model") if isinstance(item, dict) else None
        if not isinstance(model, str) or not model.startswith("applications."):
            raise RestoreRefused("data.json contains rows outside the applications app.")
    return data


def _check_empty() -> None:
    for model in apps.get_app_config("applications").get_models():
        if model is HuntSettings:
            continue
        if model.objects.exists():
            raise RestoreRefused(
                f"Database is not empty ({model.__name__} has rows). Restore only into a fresh installation."
            )
    root = _media_root()
    if root.exists() and any(p.is_file() for p in root.rglob("*")):
        raise RestoreRefused("Media folder is not empty. Restore only into a fresh installation.")


def restore_backup(zip_path: Path) -> dict:
    try:
        zf = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile as exc:
        raise RestoreRefused("Not a valid zip file.") from exc
    with zf:
        names = zf.namelist()
        _validate_names(names)
        _check_empty()

        root = _media_root().resolve()
        data = _parse_data(zf.read(DATA_NAME))
        targets = []
        seen = set()
        for name in names:
            if name.startswith(MEDIA_PREFIX) and not name.endswith("/"):
                target = (root / name[len(MEDIA_PREFIX):]).resolve()
                if not target.is_relative_to(root):
                    raise RestoreRefused(f"Unsafe path in backup: {name!r}")
                key = str(target).casefold()
                if key in seen:
                    raise RestoreRefused(f"Duplicate media path in backup: {name!r}")
                seen.add(key)
                targets.append((name, target))

        written = []
        try:
            with transaction.atomic():
                HuntSettings.objects.all().delete()
                with tempfile.TemporaryDirectory() as tmp:
                    fixture = Path(tmp) / "restore.json"
                    fixture.write_bytes(zf.read(DATA_NAME))
                    if data:
                        call_command("loaddata", str(fixture), verbosity=0)
                for name, target in targets:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    written.append(target)
                    target.write_bytes(zf.read(name))
        except BaseException:
            for target in written:
                target.unlink(missing_ok=True)
            raise
    return {"objects": len(data), "files": len(written)}
