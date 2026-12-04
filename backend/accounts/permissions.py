from rest_framework.permissions import BasePermission


class IsStaffUser(BasePermission):
    """Signed in and staff. Staff manage invites and accounts only, never other users' job data."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)
