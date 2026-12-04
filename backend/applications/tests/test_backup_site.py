import sqlite3

import pytest
from django.core.management import CommandError, call_command


def make_database(path):
    connection = sqlite3.connect(path)
    connection.execute("CREATE TABLE applications_application (id INTEGER PRIMARY KEY, role_title TEXT)")
    connection.execute("INSERT INTO applications_application (role_title) VALUES ('Dev')")
    connection.commit()
    connection.close()


def make_backup_folder(path):
    path.mkdir(parents=True)
    (path / "jobtracker.sqlite3").write_bytes(b"x")


def use_files(settings, tmp_path, monkeypatch):
    """Point the settings at a small file-based database and a media folder under tmp_path."""
    data = tmp_path / "data"
    data.mkdir()
    database = data / "jobtracker.sqlite3"
    make_database(database)
    media = data / "media"
    (media / "resumes").mkdir(parents=True)
    (media / "resumes" / "cv.pdf").write_bytes(b"cv")
    monkeypatch.setattr("applications.management.commands.backup_site.database_path", lambda: database)
    settings.MEDIA_ROOT = str(media)
    settings.DATA_DIR = data


def test_backup_site_copies_database_and_media(settings, tmp_path, monkeypatch, capsys):
    use_files(settings, tmp_path, monkeypatch)
    target = tmp_path / "backups"

    call_command("backup_site", str(target))

    folders = list(target.iterdir())
    assert len(folders) == 1
    assert str(folders[0]) in capsys.readouterr().out
    connection = sqlite3.connect(folders[0] / "jobtracker.sqlite3")
    rows = connection.execute("SELECT role_title FROM applications_application").fetchall()
    connection.close()
    assert rows == [("Dev",)]
    assert (folders[0] / "media" / "resumes" / "cv.pdf").read_bytes() == b"cv"


def test_backup_site_without_media_folder_still_backs_up_database(settings, tmp_path, monkeypatch):
    use_files(settings, tmp_path, monkeypatch)
    settings.MEDIA_ROOT = str(tmp_path / "data" / "no-such-media")
    target = tmp_path / "backups"

    call_command("backup_site", str(target))

    folder = next(target.iterdir())
    assert (folder / "jobtracker.sqlite3").exists()
    assert not (folder / "media").exists()


def test_backup_site_keeps_only_the_newest_n(settings, tmp_path, monkeypatch):
    use_files(settings, tmp_path, monkeypatch)
    target = tmp_path / "backups"
    for name in ("20250101-000000", "20250102-000000", "20250103-000000"):
        make_backup_folder(target / name)

    call_command("backup_site", str(target), "--keep", "2")

    names = sorted(folder.name for folder in target.iterdir())
    assert len(names) == 2
    assert "20250101-000000" not in names and "20250102-000000" not in names
    assert "20250103-000000" in names


def test_backup_site_two_runs_in_one_second_do_not_overwrite(settings, tmp_path, monkeypatch):
    use_files(settings, tmp_path, monkeypatch)
    target = tmp_path / "backups"

    call_command("backup_site", str(target))
    call_command("backup_site", str(target))

    assert len(list(target.iterdir())) == 2


def test_prune_never_touches_unrelated_folders(settings, tmp_path, monkeypatch):
    use_files(settings, tmp_path, monkeypatch)
    target = tmp_path / "backups"
    make_backup_folder(target / "20250101-000000")
    (target / "aaa").mkdir()
    (target / "20240101-000000").mkdir()  # right name, but no database file inside

    call_command("backup_site", str(target), "--keep", "1")

    names = sorted(folder.name for folder in target.iterdir())
    assert "aaa" in names and "20240101-000000" in names
    assert "20250101-000000" not in names
    assert len(names) == 3


def test_backup_into_data_dir_is_refused(settings, tmp_path, monkeypatch):
    use_files(settings, tmp_path, monkeypatch)
    for target in (tmp_path / "data", tmp_path / "data" / "media" / "x", tmp_path):
        with pytest.raises(CommandError):
            call_command("backup_site", str(target))
    assert not (tmp_path / "data" / "media" / "x").exists()


def test_failed_backup_leaves_no_folder(settings, tmp_path, monkeypatch):
    use_files(settings, tmp_path, monkeypatch)
    target = tmp_path / "backups"

    def broken_copy(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr("applications.management.commands.backup_site.shutil.copytree", broken_copy)
    with pytest.raises(OSError):
        call_command("backup_site", str(target))

    assert list(target.iterdir()) == []


def test_backup_stops_when_database_file_is_missing(settings, tmp_path, monkeypatch):
    use_files(settings, tmp_path, monkeypatch)
    (tmp_path / "data" / "jobtracker.sqlite3").unlink()

    with pytest.raises(CommandError):
        call_command("backup_site", str(tmp_path / "backups"))

    assert not (tmp_path / "data" / "jobtracker.sqlite3").exists()


def test_backup_keep_must_be_at_least_one(settings, tmp_path, monkeypatch):
    use_files(settings, tmp_path, monkeypatch)
    with pytest.raises(CommandError):
        call_command("backup_site", str(tmp_path / "backups"), "--keep", "0")
