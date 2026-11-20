from pathlib import Path
from jobtracker.paths import resolve_data_dir


def test_data_dir_defaults_inside_project(tmp_path):
    assert resolve_data_dir({}, tmp_path) == tmp_path / "data"


def test_data_dir_env_override(tmp_path):
    target = tmp_path / "elsewhere"
    assert resolve_data_dir({"JOBTRACKER_DATA_DIR": str(target)}, tmp_path) == target


def test_database_and_media_live_in_data_dir(settings):
    assert Path(settings.DATABASES["default"]["NAME"]) == settings.DATA_DIR / "jobtracker.sqlite3"
    assert Path(settings.MEDIA_ROOT) == settings.DATA_DIR / "media"
