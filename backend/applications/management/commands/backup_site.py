import re
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

BACKUP_NAME = re.compile(r"^\d{8}-\d{6}(-\d+)?$")


def database_path():
    """Path of the SQLite file (a function so tests can point it at a small file)."""
    return Path(settings.DATABASES["default"]["NAME"])


class Command(BaseCommand):
    help = "Copy the whole site (database and uploaded files) into a new dated folder and prune old backups."

    def add_arguments(self, parser):
        parser.add_argument("folder", help="Folder that holds the dated backup folders")
        parser.add_argument("--keep", type=int, default=14, help="How many backup folders to keep (default 14)")

    def handle(self, *args, folder, keep, **options):
        if keep < 1:
            raise CommandError("--keep must be 1 or more.")
        database = database_path()
        media = Path(settings.MEDIA_ROOT)
        if not database.is_file():
            raise CommandError(f"Database file not found: {database}")
        root = Path(folder).resolve()
        self.refuse_unsafe_destination(root, [database.resolve().parent, media.resolve(), Path(settings.DATA_DIR).resolve()])

        root.mkdir(parents=True, exist_ok=True)
        final, partial = self.new_backup_folder(root)
        try:
            # sqlite3's backup() gives a consistent copy even while the app is writing.
            source = sqlite3.connect(database)
            destination = sqlite3.connect(partial / "jobtracker.sqlite3")
            try:
                source.backup(destination)
            finally:
                destination.close()
                source.close()
            if media.exists():
                shutil.copytree(media, partial / "media")
            partial.rename(final)
        except Exception:
            shutil.rmtree(partial, ignore_errors=True)
            raise

        self.prune(root, keep)
        self.stdout.write(str(final))

    def refuse_unsafe_destination(self, root, protected):
        """The backup folder must not be, sit inside, or contain the data folder, media folder or database folder."""
        for path in protected:
            if root == path or root.is_relative_to(path) or path.is_relative_to(root):
                raise CommandError(f"Choose a backup folder away from the data ({path}).")

    def new_backup_folder(self, root):
        """Return (final folder, partial folder). Final is <root>/YYYYMMDD-HHMMSS, with -2, -3 ... if taken."""
        name = datetime.now().strftime("%Y%m%d-%H%M%S")
        final = root / name
        number = 2
        while final.exists():
            final = root / f"{name}-{number}"
            number += 1
        partial = root / f".{final.name}.partial"
        if partial.exists():
            shutil.rmtree(partial)
        partial.mkdir()
        return final, partial

    def prune(self, root, keep):
        """Delete the oldest backups beyond `keep`. Only dated folders that hold a database count as backups."""
        backups = sorted(path for path in root.iterdir()
                         if path.is_dir() and BACKUP_NAME.match(path.name) and (path / "jobtracker.sqlite3").is_file())
        for old in backups[:max(len(backups) - keep, 0)]:
            shutil.rmtree(old)
