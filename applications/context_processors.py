from django.utils import timezone

from applications.models import Reminder


def nav(request):
    """Overdue reminder count for the navigation rail badge."""
    if not request.user.is_authenticated:
        return {"overdue_count": 0}
    count = Reminder.objects.filter(done=False, due_at__lt=timezone.now()).count()
    return {"overdue_count": count}
