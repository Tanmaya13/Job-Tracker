from django.contrib import admin

from accounts.models import Invite

# Django admin is a fallback for managing access: Invite here, User by django.contrib.auth.
# No job-data model is registered anywhere (see applications/admin.py).


@admin.register(Invite)
class InviteAdmin(admin.ModelAdmin):
    list_display = ["email", "invited_by", "created_on"]
    search_fields = ["email"]
