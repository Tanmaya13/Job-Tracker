from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from applications.services.backup import RestoreRefused, restore_backup


class Command(BaseCommand):
    help = "Restore a backup zip into an empty installation."

    def add_arguments(self, parser):
        parser.add_argument("zip_path", type=Path)

    def handle(self, *args, **options):
        try:
            result = restore_backup(options["zip_path"])
        except RestoreRefused as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(f"Restored {result['objects']} objects and {result['files']} files.")
