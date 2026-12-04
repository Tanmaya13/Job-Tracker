from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.generics import CreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.response import Response

from applications.models import Interview
from applications.serializers.interview import InterviewCreateUpdateSerializer, InterviewReadSerializer
from jobtracker.constants import INTERVIEW_CREATED_MESSAGE, INTERVIEW_DELETED_MESSAGE, INTERVIEW_UPDATED_MESSAGE
from jobtracker.views import MessageSerializer

InterviewSavedSerializer = inline_serializer("InterviewSaved", {
    "message": serializers.CharField(),
    "data": InterviewReadSerializer(),
})


def own_interviews(user):
    """Interviews have no owner of their own: they belong to the owner of their application."""
    return Interview.objects.filter(application__owner=user)


class InterviewCreateApi(CreateAPIView):
    serializer_class = InterviewCreateUpdateSerializer

    def get_queryset(self):
        return own_interviews(self.request.user)

    @extend_schema(request=InterviewCreateUpdateSerializer, responses={201: InterviewSavedSerializer})
    def post(self, request, *args, **kwargs):
        return self.create(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        interview = serializer.save()
        return Response({"message": INTERVIEW_CREATED_MESSAGE, "data": InterviewReadSerializer(interview).data},
                        status=status.HTTP_201_CREATED)


class InterviewDetailApi(RetrieveUpdateDestroyAPIView):
    def get_queryset(self):
        return own_interviews(self.request.user)

    def get_serializer_class(self):
        if self.request.method == "GET":
            return InterviewReadSerializer
        return InterviewCreateUpdateSerializer

    @extend_schema(request=None, responses={200: InterviewReadSerializer})
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(request=InterviewCreateUpdateSerializer, responses={200: InterviewSavedSerializer})
    def put(self, request, *args, **kwargs):
        interview = self.get_object()
        serializer = self.get_serializer(interview, data=request.data)
        serializer.is_valid(raise_exception=True)
        interview = serializer.save()
        return Response({"message": INTERVIEW_UPDATED_MESSAGE, "data": InterviewReadSerializer(interview).data})

    @extend_schema(exclude=True)
    def patch(self, request, *args, **kwargs):
        return self.http_method_not_allowed(request, *args, **kwargs)

    @extend_schema(request=None, responses={200: MessageSerializer})
    def delete(self, request, *args, **kwargs):
        self.get_object().delete()
        return Response({"message": INTERVIEW_DELETED_MESSAGE})
