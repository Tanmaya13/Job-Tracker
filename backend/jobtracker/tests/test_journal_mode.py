import os
import sqlite3
import subprocess
import sys

from django.conf import settings


def run_check(data_dir, **extra_env):
    """Open the database with the real settings in a fresh process and print its journal mode."""
    env = {**os.environ, "DJANGO_SETTINGS_MODULE": "jobtracker.settings", "DJANGO_SECRET_KEY": "test-only",
           "JOBTRACKER_DATA_DIR": str(data_dir), **extra_env}
    code = ("import django; django.setup(); from django.db import connection; c = connection.cursor(); "
            "c.execute('PRAGMA journal_mode'); print(c.fetchone()[0])")
    return subprocess.run([sys.executable, "-c", code], cwd=settings.BASE_DIR, env=env, capture_output=True, text=True)


def test_wal_mode(tmp_path):
    result = run_check(tmp_path, SQLITE_JOURNAL_MODE="WAL")
    assert result.stdout.strip() == "wal", result.stderr


def test_delete_mode_converts_an_existing_wal_database(tmp_path):
    database = sqlite3.connect(tmp_path / "jobtracker.sqlite3")
    database.execute("PRAGMA journal_mode=WAL")
    database.execute("CREATE TABLE note (text)")
    database.execute("INSERT INTO note VALUES ('kept')")
    database.commit()
    database.close()

    result = run_check(tmp_path, SQLITE_JOURNAL_MODE="DELETE")

    assert result.stdout.strip() == "delete", result.stderr
    database = sqlite3.connect(tmp_path / "jobtracker.sqlite3")
    assert database.execute("SELECT text FROM note").fetchall() == [("kept",)]
    database.close()


def test_unknown_journal_mode_is_refused(tmp_path):
    result = run_check(tmp_path, SQLITE_JOURNAL_MODE="WALL")
    assert result.returncode != 0
    assert "WALL" in result.stderr
