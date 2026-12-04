from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.generics import CreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from applications.models import Application, Contact
from applications.serializers.contact import (ContactCreateUpdateSerializer, ContactDetailSerializer,
                                              ContactFilterSerializer, ContactReadSerializer)
from jobtracker.constants import (CONTACT_CREATED_MESSAGE, CONTACT_DELETED_MESSAGE, CONTACT_LINKED_MESSAGE,
                                  CONTACT_UNLINKED_MESSAGE, CONTACT_UPDATED_MESSAGE)
from jobtracker.generic_filter import GenericFilterApi
from jobtracker.scoping import owned_by
from jobtracker.views import MessageSerializer

ContactSavedSerializer = inline_serializer("ContactSaved", {
    "message": serializers.CharField(),
    "data": ContactReadSerializer(),
})
ContactListSerializer = inline_serializer("ContactList", {
    "count": serializers.IntegerField(),
    "results": ContactReadSerializer(many=True),
})


def own_contacts(user):
    return owned_by(Contact.objects.all(), user).select_related("company")


class ContactFilterApi(GenericFilterApi):
    serializer_class = ContactFilterSerializer
    read_serializer_class = ContactReadSerializer
    model = Contact

    def get_queryset(self):
        return own_contacts(self.request.user)

    def get_filter_query(self, data):
        # "search" is handled in apply_extra_filters, not as a field lookup.
        return super().get_filter_query({key: value for key, value in data.items() if key != "search"})

    def apply_extra_filters(self, queryset, data):
        search = (data.get("search") or "").strip()
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(company__name__icontains=search) | Q(email__icontains=search)
            )
        return queryset

    def apply_ordering(self, queryset, order_by, order_type):
        if order_by is None:
            return queryset.order_by("name", "id")
        return super().apply_ordering(queryset, order_by, order_type)

    @extend_schema(request=ContactFilterSerializer, responses={200: ContactListSerializer})
    def post(self, request):
        return super().post(request)


class ContactCreateApi(CreateAPIView):
    serializer_class = ContactCreateUpdateSerializer

    def get_queryset(self):
        return own_contacts(self.request.user)

    @extend_schema(request=ContactCreateUpdateSerializer, responses={201: ContactSavedSerializer})
    def post(self, request, *args, **kwargs):
        return self.create(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        contact = serializer.save()
        return Response({"message": CONTACT_CREATED_MESSAGE, "data": ContactReadSerializer(contact).data},
                        status=status.HTTP_201_CREATED)


class ContactDetailApi(RetrieveUpdateDestroyAPIView):
    def get_queryset(self):
        return own_contacts(self.request.user)

    def get_serializer_class(self):
        if self.request.method == "GET":
            return ContactDetailSerializer
        return ContactCreateUpdateSerializer

    @extend_schema(request=None, responses={200: ContactDetailSerializer})
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(request=ContactCreateUpdateSerializer, responses={200: ContactSavedSerializer})
    def put(self, request, *args, **kwargs):
        contact = self.get_object()
        serializer = self.get_serializer(contact, data=request.data)
        serializer.is_valid(raise_exception=True)
        contact = serializer.save()
        return Response({"message": CONTACT_UPDATED_MESSAGE, "data": ContactReadSerializer(contact).data})

    @extend_schema(exclude=True)
    def patch(self, request, *args, **kwargs):
        return self.http_method_not_allowed(request, *args, **kwargs)

    @extend_schema(request=None, responses={200: MessageSerializer})
    def delete(self, request, *args, **kwargs):
        self.get_object().delete()
        return Response({"message": CONTACT_DELETED_MESSAGE})


class ApplicationContactApi(APIView):
    """Link (POST) or unlink (DELETE) one of the user's contacts on one of the user's applications."""

    def find_both(self, request, pk, contact_pk):
        app = get_object_or_404(owned_by(Application.objects.all(), request.user), pk=pk)
        contact = get_object_or_404(owned_by(Contact.objects.all(), request.user), pk=contact_pk)
        return app, contact

    @extend_schema(request=None, responses={200: MessageSerializer})
    def post(self, request, pk, contact_pk):
        app, contact = self.find_both(request, pk, contact_pk)
        app.contacts.add(contact)
        return Response({"message": CONTACT_LINKED_MESSAGE})

    @extend_schema(request=None, responses={200: MessageSerializer})
    def delete(self, request, pk, contact_pk):
        app, contact = self.find_both(request, pk, contact_pk)
        app.contacts.remove(contact)
        return Response({"message": CONTACT_UNLINKED_MESSAGE})
