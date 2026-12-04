from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.generics import CreateAPIView, GenericAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from applications.models import Application, StatusChange
from applications.serializers.application import (ApplicationCreateSerializer, ApplicationDetailSerializer,
                                                  ApplicationFilterSerializer, ApplicationReadSerializer,
                                                  StatusActionSerializer, StatusChangeReadSerializer,
                                                  StatusChangeUpdateSerializer, ApplicationUpdateSerializer)
from applications.services.applications import board_columns, change_status, follow_up_suggestion
from applications.status import Status
from jobtracker.constants import (APPLICATION_CREATED_MESSAGE, APPLICATION_DELETED_MESSAGE,
                                  APPLICATION_UPDATED_MESSAGE, STATUS_CHANGE_UPDATED_MESSAGE,
                                  STATUS_CHANGED_MESSAGE, STATUS_UNCHANGED_MESSAGE)
from jobtracker.generic_filter import GenericFilterApi
from jobtracker.scoping import owned_by
from jobtracker.views import MessageSerializer

ApplicationCreatedSerializer = inline_serializer("ApplicationCreated", {
    "message": serializers.CharField(),
    "data": ApplicationReadSerializer(),
    "offer_follow_up": serializers.BooleanField(),
})
ApplicationSavedSerializer = inline_serializer("ApplicationSaved", {
    "message": serializers.CharField(),
    "data": ApplicationReadSerializer(),
})
ApplicationListSerializer = inline_serializer("ApplicationList", {
    "count": serializers.IntegerField(),
    "results": ApplicationReadSerializer(many=True),
})
StatusChangedSerializer = inline_serializer("StatusChanged", {
    "message": serializers.CharField(),
    "data": ApplicationReadSerializer(),
    "follow_up": inline_serializer("FollowUp", {
        "title": serializers.CharField(),
        "due_at": serializers.DateTimeField(),
    }, allow_null=True),
})
StatusChangeSavedSerializer = inline_serializer("StatusChangeSaved", {
    "message": serializers.CharField(),
    "data": StatusChangeReadSerializer(),
})
BoardSerializer = inline_serializer("Board", {
    "columns": inline_serializer("BoardColumn", {
        "status": serializers.CharField(),
        "label": serializers.CharField(),
        "applications": inline_serializer("BoardCard", {
            "id": serializers.IntegerField(),
            "company_name": serializers.CharField(),
            "role_title": serializers.CharField(),
            "source": serializers.CharField(),
            "priority": serializers.CharField(),
            "days_in_stage": serializers.IntegerField(),
        }, many=True),
    }, many=True),
})


def own_applications(user):
    """The user's applications with what the read serializers need, loaded in one go."""
    return owned_by(Application.objects.all(), user).select_related("company", "resume").prefetch_related("contacts")


class ApplicationFilterApi(GenericFilterApi):
    serializer_class = ApplicationFilterSerializer
    read_serializer_class = ApplicationReadSerializer
    model = Application

    def get_queryset(self):
        return own_applications(self.request.user)

    def get_filter_query(self, data):
        # "search" is handled in apply_extra_filters, not as a field lookup.
        return super().get_filter_query({key: value for key, value in data.items() if key != "search"})

    def apply_extra_filters(self, queryset, data):
        search = (data.get("search") or "").strip()
        if search:
            queryset = queryset.filter(
                Q(company__name__icontains=search) | Q(role_title__icontains=search) | Q(notes__icontains=search)
            )
        return queryset

    def apply_ordering(self, queryset, order_by, order_type):
        if order_by == "company":
            prefix = "-" if order_type == "desc" else ""
            return queryset.order_by(f"{prefix}company__name", "id")
        return super().apply_ordering(queryset, order_by, order_type)

    @extend_schema(request=ApplicationFilterSerializer, responses={200: ApplicationListSerializer})
    def post(self, request):
        return super().post(request)


class ApplicationCreateApi(CreateAPIView):
    serializer_class = ApplicationCreateSerializer

    def get_queryset(self):
        return own_applications(self.request.user)

    @extend_schema(request=ApplicationCreateSerializer, responses={201: ApplicationCreatedSerializer})
    def post(self, request, *args, **kwargs):
        return self.create(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        app = serializer.save()
        offer_follow_up = app.status == Status.APPLIED and app.date_applied == timezone.localdate()
        return Response({
            "message": APPLICATION_CREATED_MESSAGE,
            "data": ApplicationReadSerializer(app).data,
            "offer_follow_up": offer_follow_up,
        }, status=status.HTTP_201_CREATED)


class ApplicationDetailApi(RetrieveUpdateDestroyAPIView):
    def get_queryset(self):
        return own_applications(self.request.user).select_related("offer").prefetch_related(
            "interviews", "reminders__application__company", "contacts__company")

    def get_serializer_class(self):
        if self.request.method == "GET":
            return ApplicationDetailSerializer
        return ApplicationUpdateSerializer

    @extend_schema(request=None, responses={200: ApplicationDetailSerializer})
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(request=ApplicationUpdateSerializer, responses={200: ApplicationSavedSerializer})
    def put(self, request, *args, **kwargs):
        app = self.get_object()
        serializer = self.get_serializer(app, data=request.data)
        serializer.is_valid(raise_exception=True)
        app = serializer.save()
        return Response({"message": APPLICATION_UPDATED_MESSAGE, "data": ApplicationReadSerializer(app).data})

    @extend_schema(exclude=True)
    def patch(self, request, *args, **kwargs):
        return self.http_method_not_allowed(request, *args, **kwargs)

    @extend_schema(request=None, responses={200: MessageSerializer})
    def delete(self, request, *args, **kwargs):
        self.get_object().delete()
        return Response({"message": APPLICATION_DELETED_MESSAGE})


class ApplicationStatusApi(GenericAPIView):
    serializer_class = StatusActionSerializer

    @extend_schema(request=StatusActionSerializer,
                   responses={200: StatusChangedSerializer})
    def post(self, request, pk):
        app = get_object_or_404(own_applications(request.user), pk=pk)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]

        now = timezone.now()
        follow_up = None
        app.modified_by = request.user.pk
        if change_status(app, new_status, now=now) is None:
            return Response({"message": STATUS_UNCHANGED_MESSAGE, "data": ApplicationReadSerializer(app).data,
                             "follow_up": follow_up})

        if new_status == Status.APPLIED:
            suggestion = follow_up_suggestion(app, now=now)
            follow_up = {"title": suggestion["title"], "due_at": suggestion["due_at"]}
        return Response({"message": STATUS_CHANGED_MESSAGE, "data": ApplicationReadSerializer(app).data,
                         "follow_up": follow_up})


class StatusChangeApi(GenericAPIView):
    """Correct the date of one entry of an application's timeline."""
    serializer_class = StatusChangeUpdateSerializer

    @extend_schema(request=StatusChangeUpdateSerializer, responses={200: StatusChangeSavedSerializer})
    def put(self, request, pk):
        own = StatusChange.objects.filter(application__in=owned_by(Application.objects.all(), request.user))
        change = get_object_or_404(own, pk=pk)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        change.changed_at = serializer.validated_data["changed_at"]
        change.modified_by = request.user.pk
        change.save()
        return Response({"message": STATUS_CHANGE_UPDATED_MESSAGE, "data": StatusChangeReadSerializer(change).data})


class BoardApi(APIView):
    @extend_schema(request=None, responses={200: BoardSerializer})
    def get(self, request):
        columns = board_columns(
            request.user,
            source=request.query_params.get("source", ""),
            priority=request.query_params.get("priority", ""),
            show_closed=request.query_params.get("show_closed") == "1",
        )
        return Response({"columns": columns})
