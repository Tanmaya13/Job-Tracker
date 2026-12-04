from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.generics import RetrieveUpdateAPIView
from rest_framework.response import Response

from applications.models import HuntSettings
from applications.serializers.hunt import HuntSettingsSerializer
from jobtracker.constants import HUNT_SETTINGS_UPDATED_MESSAGE

HuntSettingsSavedSerializer = inline_serializer("HuntSettingsSaved", {
    "message": serializers.CharField(),
    "data": HuntSettingsSerializer(),
})


class HuntSettingsDetailApi(RetrieveUpdateAPIView):
    """The signed-in user's own settings row (created on first use)."""
    serializer_class = HuntSettingsSerializer

    def get_object(self):
        return HuntSettings.load(self.request.user)

    @extend_schema(request=None, responses={200: HuntSettingsSerializer})
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(request=HuntSettingsSerializer, responses={200: HuntSettingsSavedSerializer})
    def put(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_object(), data=request.data)
        serializer.is_valid(raise_exception=True)
        hunt_settings = serializer.save(modified_by=request.user.pk)
        return Response({"message": HUNT_SETTINGS_UPDATED_MESSAGE, "data": HuntSettingsSerializer(hunt_settings).data})

    @extend_schema(exclude=True)
    def patch(self, request, *args, **kwargs):
        return self.http_method_not_allowed(request, *args, **kwargs)
