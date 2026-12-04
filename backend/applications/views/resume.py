import os

from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiTypes, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.generics import CreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from applications.models import Resume
from applications.serializers.resume import (ResumeCreateSerializer, ResumeFilterSerializer, ResumeReadSerializer,
                                             ResumeUpdateSerializer)
from jobtracker.constants import (RESUME_CREATED_MESSAGE, RESUME_DELETED_MESSAGE, RESUME_FILE_MISSING_MESSAGE,
                                  RESUME_UPDATED_MESSAGE)
from jobtracker.generic_filter import GenericFilterApi
from jobtracker.scoping import owned_by
from jobtracker.views import MessageSerializer

ResumeSavedSerializer = inline_serializer("ResumeSaved", {
    "message": serializers.CharField(),
    "data": ResumeReadSerializer(),
})
ResumeListSerializer = inline_serializer("ResumeList", {
    "count": serializers.IntegerField(),
    "results": ResumeReadSerializer(many=True),
})


def own_resumes(user):
    return owned_by(Resume.objects.all(), user)


class ResumeFilterApi(GenericFilterApi):
    serializer_class = ResumeFilterSerializer
    read_serializer_class = ResumeReadSerializer
    model = Resume

    def get_queryset(self):
        return own_resumes(self.request.user)

    def apply_ordering(self, queryset, order_by, order_type):
        if order_by is None:
            return queryset.order_by("-uploaded_on", "-id")
        return super().apply_ordering(queryset, order_by, order_type)

    @extend_schema(request=ResumeFilterSerializer, responses={200: ResumeListSerializer})
    def post(self, request):
        return super().post(request)


class ResumeCreateApi(CreateAPIView):
    serializer_class = ResumeCreateSerializer
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return own_resumes(self.request.user)

    @extend_schema(request={"multipart/form-data": ResumeCreateSerializer}, responses={201: ResumeSavedSerializer})
    def post(self, request, *args, **kwargs):
        return self.create(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resume = serializer.save()
        return Response({"message": RESUME_CREATED_MESSAGE, "data": ResumeReadSerializer(resume).data},
                        status=status.HTTP_201_CREATED)


class ResumeDetailApi(RetrieveUpdateDestroyAPIView):
    def get_queryset(self):
        return own_resumes(self.request.user)

    def get_serializer_class(self):
        if self.request.method == "GET":
            return ResumeReadSerializer
        return ResumeUpdateSerializer

    @extend_schema(request=None, responses={200: ResumeReadSerializer})
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(request=ResumeUpdateSerializer, responses={200: ResumeSavedSerializer})
    def put(self, request, *args, **kwargs):
        resume = self.get_object()
        serializer = self.get_serializer(resume, data=request.data)
        serializer.is_valid(raise_exception=True)
        resume = serializer.save()
        return Response({"message": RESUME_UPDATED_MESSAGE, "data": ResumeReadSerializer(resume).data})

    @extend_schema(exclude=True)
    def patch(self, request, *args, **kwargs):
        return self.http_method_not_allowed(request, *args, **kwargs)

    @extend_schema(request=None, responses={200: MessageSerializer})
    def delete(self, request, *args, **kwargs):
        resume = self.get_object()
        resume.file.delete(save=False)  # remove the stored file too
        resume.delete()
        return Response({"message": RESUME_DELETED_MESSAGE})


class ResumeDownloadApi(APIView):
    @extend_schema(request=None, responses={(200, "application/octet-stream"): OpenApiTypes.BINARY})
    def get(self, request, pk):
        resume = get_object_or_404(own_resumes(request.user), pk=pk)
        try:
            handle = resume.file.open("rb")
        except (FileNotFoundError, ValueError):
            raise Http404(RESUME_FILE_MISSING_MESSAGE)
        return FileResponse(handle, as_attachment=True, filename=os.path.basename(resume.file.name))
