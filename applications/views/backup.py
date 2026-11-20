from django.http import HttpResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

from applications.services.backup import build_backup_zip


@require_GET
def backup_download(request):
    filename = f"jobs-tracker-backup-{timezone.localdate():%Y%m%d}.zip"
    response = HttpResponse(build_backup_zip(), content_type="application/zip")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
