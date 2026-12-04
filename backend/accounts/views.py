import logging

from django.contrib.auth import get_user_model, logout
from django.http import HttpResponse
from drf_spectacular.utils import OpenApiTypes, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.generics import CreateAPIView, GenericAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Invite
from accounts.permissions import IsStaffUser
from accounts.serializers import (AccountDeleteSerializer, InviteCreateUpdateSerializer, InviteFilterSerializer,
                                  InviteReadSerializer, UserActiveSerializer, UserFilterSerializer,
                                  UserReadSerializer)
from accounts.services import delete_account, normalise_email, send_invite_notice, user_exists_with_email
from applications.services.export import build_user_export
from jobtracker.constants import (ACCOUNT_DELETED_MESSAGE, CANNOT_DEACTIVATE_SELF_MESSAGE,
                                  CONFIRM_EMAIL_MISMATCH_MESSAGE, INVITE_CREATED_MESSAGE, INVITE_DELETED_MESSAGE,
                                  INVITE_EMAIL_FAILED_MESSAGE, INVITE_USED_MESSAGE, USER_ACTIVATED_MESSAGE,
                                  USER_DEACTIVATED_MESSAGE)
from jobtracker.generic_filter import GenericFilterApi
from jobtracker.views import MessageSerializer

logger = logging.getLogger("JobTracker")
User = get_user_model()

InviteSavedSerializer = inline_serializer("InviteSaved", {
    "message": serializers.CharField(),
    "data": InviteReadSerializer(),
})
InviteListSerializer = inline_serializer("InviteList", {
    "count": serializers.IntegerField(),
    "results": InviteReadSerializer(many=True),
})
UserSavedSerializer = inline_serializer("UserSaved", {
    "message": serializers.CharField(),
    "data": UserReadSerializer(),
})
UserListSerializer = inline_serializer("UserList", {
    "count": serializers.IntegerField(),
    "results": UserReadSerializer(many=True),
})


def error_response(message):
    return Response({"message": message, "error": message}, status=status.HTTP_400_BAD_REQUEST)


# --- Invites (staff only) -------------------------------------------------------------------
# Invites and accounts are not job data, so these lists are not owner-scoped: staff see all.

class InviteFilterApi(GenericFilterApi):
    permission_classes = [IsStaffUser]
    serializer_class = InviteFilterSerializer
    read_serializer_class = InviteReadSerializer
    model = Invite

    def get_queryset(self):
        return Invite.objects.select_related("invited_by")

    @extend_schema(request=InviteFilterSerializer, responses={200: InviteListSerializer})
    def post(self, request):
        return super().post(request)


class InviteCreateApi(CreateAPIView):
    permission_classes = [IsStaffUser]
    serializer_class = InviteCreateUpdateSerializer
    queryset = Invite.objects.all()

    @extend_schema(request=InviteCreateUpdateSerializer, responses={201: InviteSavedSerializer})
    def post(self, request, *args, **kwargs):
        return self.create(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invite = serializer.save()
        message = INVITE_CREATED_MESSAGE
        try:
            send_invite_notice(invite)
        except Exception:
            # The invite stands; the admin is told the mail failed and can share the link themselves.
            logger.exception("Invite notice to invite %s could not be sent", invite.pk)
            message = INVITE_EMAIL_FAILED_MESSAGE
        return Response({"message": message, "data": InviteReadSerializer(invite).data},
                        status=status.HTTP_201_CREATED)


class InviteDetailApi(GenericAPIView):
    permission_classes = [IsStaffUser]
    queryset = Invite.objects.all()

    @extend_schema(request=None, responses={200: MessageSerializer})
    def delete(self, request, pk):
        invite = self.get_object()
        if user_exists_with_email(invite.email):
            # Someone joined with it: revoking would not lock them out. Deactivate the user instead.
            return error_response(INVITE_USED_MESSAGE)
        invite.delete()
        return Response({"message": INVITE_DELETED_MESSAGE})


# --- Users (staff only) ---------------------------------------------------------------------

class UserFilterApi(GenericFilterApi):
    permission_classes = [IsStaffUser]
    serializer_class = UserFilterSerializer
    read_serializer_class = UserReadSerializer
    model = User

    def get_queryset(self):
        return User.objects.all()

    @extend_schema(request=UserFilterSerializer, responses={200: UserListSerializer})
    def post(self, request):
        return super().post(request)


class UserActiveApi(GenericAPIView):
    """Deactivate (blocks sign-in, ends sessions, keeps data) or reactivate a user."""
    permission_classes = [IsStaffUser]
    serializer_class = UserActiveSerializer
    queryset = User.objects.all()

    @extend_schema(request=UserActiveSerializer, responses={200: UserSavedSerializer})
    def put(self, request, pk):
        user = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        is_active = serializer.validated_data["is_active"]
        if user.pk == request.user.pk and not is_active:
            return error_response(CANNOT_DEACTIVATE_SELF_MESSAGE)
        # is_active=False is enough to end their sessions: Django's auth backend refuses an
        # inactive user when it loads the session user on the next request.
        user.is_active = is_active
        user.save(update_fields=["is_active"])
        logger.info("User %s set is_active=%s by %s", user.pk, is_active, request.user.pk)
        message = USER_ACTIVATED_MESSAGE if is_active else USER_DEACTIVATED_MESSAGE
        return Response({"message": message, "data": UserReadSerializer(user).data})


# --- My account (any signed-in user) --------------------------------------------------------

class AccountExportApi(APIView):
    @extend_schema(request=None, responses={(200, "application/zip"): OpenApiTypes.BINARY})
    def get(self, request):
        response = HttpResponse(build_user_export(request.user), content_type="application/zip")
        response["Content-Disposition"] = 'attachment; filename="jobs-tracker-export.zip"'
        return response


class AccountDeleteApi(APIView):
    @extend_schema(request=AccountDeleteSerializer, responses={200: MessageSerializer})
    def post(self, request):
        serializer = AccountDeleteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if normalise_email(serializer.validated_data["confirm_email"]) != normalise_email(user.email):
            return error_response(CONFIRM_EMAIL_MISMATCH_MESSAGE)
        delete_account(user)
        logout(request._request)  # end the session too
        return Response({"message": ACCOUNT_DELETED_MESSAGE})
