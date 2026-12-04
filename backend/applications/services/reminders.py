"""Reminder states: overdue = not done and past due, upcoming = not done and due later, done."""
from django.utils import timezone

from applications.models import Reminder
from jobtracker.scoping import owned_by


def filter_by_state(queryset, state, now=None):
    now = now or timezone.now()
    if state == "done":
        return queryset.filter(done=True)
    pending = queryset.filter(done=False)
    if state == "overdue":
        return pending.filter(due_at__lt=now)
    if state == "upcoming":
        return pending.filter(due_at__gte=now)
    return queryset


def overdue_reminders(user, now=None):
    return filter_by_state(owned_by(Reminder.objects.all(), user), "overdue", now)
