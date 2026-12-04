from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.generics import CreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.response import Response

from applications.models import Application, Company
from applications.serializers.company import (CompanyCreateUpdateSerializer, CompanyFilterSerializer,
                                              CompanyReadSerializer)
from jobtracker.constants import (COMPANY_CREATED_MESSAGE, COMPANY_DELETED_MESSAGE, COMPANY_IN_USE_MESSAGE,
                                  COMPANY_UPDATED_MESSAGE)
from jobtracker.generic_filter import GenericFilterApi
from jobtracker.scoping import owned_by
from jobtracker.views import MessageSerializer

CompanySavedSerializer = inline_serializer("CompanySaved", {
    "message": serializers.CharField(),
    "data": CompanyReadSerializer(),
})
CompanyListSerializer = inline_serializer("CompanyList", {
    "count": serializers.IntegerField(),
    "results": CompanyReadSerializer(many=True),
})


class CompanyFilterApi(GenericFilterApi):
    serializer_class = CompanyFilterSerializer
    read_serializer_class = CompanyReadSerializer
    model = Company

    def get_queryset(self):
        return owned_by(Company.objects.all(), self.request.user)

    def get_filter_query(self, data):
        # "search" is handled in apply_extra_filters, not as a field lookup.
        return super().get_filter_query({key: value for key, value in data.items() if key != "search"})

    def apply_extra_filters(self, queryset, data):
        search = (data.get("search") or "").strip()
        if search:
            queryset = queryset.filter(name__icontains=search)
        return queryset

    @extend_schema(request=CompanyFilterSerializer, responses={200: CompanyListSerializer})
    def post(self, request):
        return super().post(request)


class CompanyCreateApi(CreateAPIView):
    serializer_class = CompanyCreateUpdateSerializer

    def get_queryset(self):
        return owned_by(Company.objects.all(), self.request.user)

    @extend_schema(request=CompanyCreateUpdateSerializer, responses={201: CompanySavedSerializer})
    def post(self, request, *args, **kwargs):
        return self.create(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        company = serializer.save(owner=request.user, created_by=request.user.pk, modified_by=request.user.pk)
        return Response({"message": COMPANY_CREATED_MESSAGE, "data": CompanyReadSerializer(company).data},
                        status=status.HTTP_201_CREATED)


class CompanyDetailApi(RetrieveUpdateDestroyAPIView):
    def get_queryset(self):
        return owned_by(Company.objects.all(), self.request.user)

    def get_serializer_class(self):
        if self.request.method == "GET":
            return CompanyReadSerializer
        return CompanyCreateUpdateSerializer

    @extend_schema(request=None, responses={200: CompanyReadSerializer})
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(request=CompanyCreateUpdateSerializer, responses={200: CompanySavedSerializer})
    def put(self, request, *args, **kwargs):
        company = self.get_object()
        serializer = self.get_serializer(company, data=request.data)
        serializer.is_valid(raise_exception=True)
        company = serializer.save(modified_by=request.user.pk)
        return Response({"message": COMPANY_UPDATED_MESSAGE, "data": CompanyReadSerializer(company).data})

    @extend_schema(exclude=True)
    def patch(self, request, *args, **kwargs):
        return self.http_method_not_allowed(request, *args, **kwargs)

    @extend_schema(request=None, responses={200: MessageSerializer})
    def delete(self, request, *args, **kwargs):
        company = self.get_object()
        if owned_by(Application.objects.filter(company=company), request.user).exists():
            raise serializers.ValidationError(COMPANY_IN_USE_MESSAGE)
        company.delete()
        return Response({"message": COMPANY_DELETED_MESSAGE})
