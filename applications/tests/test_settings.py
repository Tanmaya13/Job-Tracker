from pathlib import Path
import importlib
from jobtracker import settings as project_settings
from jobtracker.paths import resolve_data_dir


def test_data_dir_defaults_inside_project(tmp_path):
    assert resolve_data_dir({}, tmp_path) == tmp_path / "data"


def test_data_dir_env_override(tmp_path):
    target = tmp_path / "elsewhere"
    assert resolve_data_dir({"JOBTRACKER_DATA_DIR": str(target)}, tmp_path) == target


def test_database_and_media_live_in_data_dir():
    # pytest-django mutates DATABASES NAME in place (in-memory) once any db
    # test has run, so re-evaluate the settings module to see the real config.
    s = importlib.reload(project_settings)
    assert Path(s.DATABASES["default"]["NAME"]) == s.DATA_DIR / "jobtracker.sqlite3"
    assert Path(s.MEDIA_ROOT) == s.DATA_DIR / "media"
