from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.generics import CreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.response import Response

from applications.models import Reminder
from applications.serializers.reminder import (ReminderCreateUpdateSerializer, ReminderFilterSerializer,
                                               ReminderReadSerializer)
from applications.services.reminders import filter_by_state
from jobtracker.constants import REMINDER_CREATED_MESSAGE, REMINDER_DELETED_MESSAGE, REMINDER_UPDATED_MESSAGE
from jobtracker.generic_filter import GenericFilterApi
from jobtracker.scoping import owned_by
from jobtracker.views import MessageSerializer

ReminderSavedSerializer = inline_serializer("ReminderSaved", {
    "message": serializers.CharField(),
    "data": ReminderReadSerializer(),
})
ReminderListSerializer = inline_serializer("ReminderList", {
    "count": serializers.IntegerField(),
    "results": ReminderReadSerializer(many=True),
})


def own_reminders(user):
    return owned_by(Reminder.objects.all(), user).select_related("application__company")


class ReminderFilterApi(GenericFilterApi):
    serializer_class = ReminderFilterSerializer
    read_serializer_class = ReminderReadSerializer
    model = Reminder

    def get_queryset(self):
        return own_reminders(self.request.user)

    def get_filter_query(self, data):
        # "state" and "application_id" are handled in apply_extra_filters.
        skipped = ("state", "application_id")
        return super().get_filter_query({key: value for key, value in data.items() if key not in skipped})

    def apply_extra_filters(self, queryset, data):
        if data.get("state"):
            queryset = filter_by_state(queryset, data["state"])
        if data.get("application_id") is not None:
            queryset = queryset.filter(application_id=data["application_id"])
        return queryset

    @extend_schema(request=ReminderFilterSerializer, responses={200: ReminderListSerializer})
    def post(self, request):
        return super().post(request)


class ReminderCreateApi(CreateAPIView):
    serializer_class = ReminderCreateUpdateSerializer

    def get_queryset(self):
        return own_reminders(self.request.user)

    @extend_schema(request=ReminderCreateUpdateSerializer, responses={201: ReminderSavedSerializer})
    def post(self, request, *args, **kwargs):
        return self.create(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reminder = serializer.save()
        return Response({"message": REMINDER_CREATED_MESSAGE, "data": ReminderReadSerializer(reminder).data},
                        status=status.HTTP_201_CREATED)


class ReminderDetailApi(RetrieveUpdateDestroyAPIView):
    def get_queryset(self):
        return own_reminders(self.request.user)

    def get_serializer_class(self):
        if self.request.method == "GET":
            return ReminderReadSerializer
        return ReminderCreateUpdateSerializer

    @extend_schema(request=None, responses={200: ReminderReadSerializer})
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(request=ReminderCreateUpdateSerializer, responses={200: ReminderSavedSerializer})
    def put(self, request, *args, **kwargs):
        reminder = self.get_object()
        serializer = self.get_serializer(reminder, data=request.data)
        serializer.is_valid(raise_exception=True)
        reminder = serializer.save()
        return Response({"message": REMINDER_UPDATED_MESSAGE, "data": ReminderReadSerializer(reminder).data})

    @extend_schema(exclude=True)
    def patch(self, request, *args, **kwargs):
        return self.http_method_not_allowed(request, *args, **kwargs)

    @extend_schema(request=None, responses={200: MessageSerializer})
    def delete(self, request, *args, **kwargs):
        self.get_object().delete()
        return Response({"message": REMINDER_DELETED_MESSAGE})
