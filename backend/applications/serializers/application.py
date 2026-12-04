from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema_field, inline_serializer
from rest_framework import serializers

from applications.models import Application, Company, Contact, Resume, StatusChange
from applications.serializers.contact import ContactReadSerializer
from applications.serializers.interview import InterviewReadSerializer
from applications.serializers.offer import OfferReadSerializer
from applications.serializers.reminder import ReminderReadSerializer
from applications.services.applications import create_application
from applications.status import Status
from jobtracker.constants import (CONTACT_NOT_FOUND_MESSAGE, DATE_APPLIED_FUTURE_MESSAGE,
                                  RESUME_NOT_FOUND_MESSAGE)
from jobtracker.scoping import owned_by


APPLICATION_ORDER_CHOICES = ["company", "date_applied", "status", "modified_on"]


class ApplicationFilterSerializer(serializers.Serializer):
    # No min_value on page/page_size: GenericFilterApi answers bad paging with its own message.
    search = serializers.CharField(required=False, allow_blank=True)
    status = serializers.ListField(child=serializers.ChoiceField(choices=Status.choices), required=False)
    source = serializers.ListField(child=serializers.ChoiceField(choices=Application.Source.choices), required=False)
    priority = serializers.ListField(child=serializers.ChoiceField(choices=Application.Priority.choices), required=False)
    page = serializers.IntegerField(required=False)
    page_size = serializers.IntegerField(required=False)
    order_by = serializers.ChoiceField(choices=APPLICATION_ORDER_CHOICES, required=False)
    order_type = serializers.ChoiceField(choices=["asc", "desc"], required=False)


class ApplicationReadSerializer(serializers.ModelSerializer):
    company = serializers.SerializerMethodField()
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    resume = serializers.SerializerMethodField()
    contact_ids = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = [
            "id", "company", "role_title", "job_url", "source", "date_applied", "status", "status_label",
            "location", "work_mode", "salary_range", "resume", "priority", "notes", "contact_ids",
            "created_on", "modified_on",
        ]

    @extend_schema_field(inline_serializer("ApplicationCompany", {"id": serializers.IntegerField(), "name": serializers.CharField()}))
    def get_company(self, obj):
        return {"id": obj.company_id, "name": obj.company.name}

    @extend_schema_field(inline_serializer("ApplicationResume", {"id": serializers.IntegerField(), "label": serializers.CharField()}, allow_null=True))
    def get_resume(self, obj):
        if obj.resume is None:
            return None
        return {"id": obj.resume_id, "label": obj.resume.label}

    @extend_schema_field(serializers.ListField(child=serializers.IntegerField()))
    def get_contact_ids(self, obj):
        return sorted(contact.pk for contact in obj.contacts.all())


class StatusChangeReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = StatusChange
        fields = ["id", "from_status", "to_status", "changed_at"]


class ApplicationDetailSerializer(ApplicationReadSerializer):
    timeline = StatusChangeReadSerializer(source="status_changes", many=True, read_only=True)
    interviews = InterviewReadSerializer(many=True, read_only=True)
    reminders = ReminderReadSerializer(many=True, read_only=True)
    contacts = ContactReadSerializer(many=True, read_only=True)
    offer = OfferReadSerializer(read_only=True, allow_null=True)  # null when the application has no offer

    class Meta(ApplicationReadSerializer.Meta):
        fields = ApplicationReadSerializer.Meta.fields + ["timeline", "interviews", "reminders", "contacts", "offer"]


class ApplicationWriteSerializer(serializers.ModelSerializer):
    """Fields and checks shared by create and update (status is create-only, see below)."""
    company_name = serializers.CharField(max_length=200, write_only=True)
    resume_id = serializers.IntegerField(required=False, allow_null=True)
    contact_ids = serializers.ListField(child=serializers.IntegerField(), required=False)

    class Meta:
        model = Application
        fields = [
            "company_name", "role_title", "job_url", "source", "date_applied", "location",
            "work_mode", "salary_range", "resume_id", "priority", "notes", "contact_ids",
        ]

    def validate_company_name(self, value):
        return value.strip()

    def validate_date_applied(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError(DATE_APPLIED_FUTURE_MESSAGE)
        return value

    def validate_resume_id(self, value):
        if value is not None and not owned_by(Resume.objects.filter(pk=value), self.context["request"].user).exists():
            raise serializers.ValidationError(RESUME_NOT_FOUND_MESSAGE)
        return value

    def validate_contact_ids(self, value):
        ids = set(value)
        own = owned_by(Contact.objects.filter(pk__in=ids), self.context["request"].user)
        if own.count() != len(ids):
            raise serializers.ValidationError(CONTACT_NOT_FOUND_MESSAGE)
        return value



class ApplicationCreateSerializer(ApplicationWriteSerializer):
    class Meta(ApplicationWriteSerializer.Meta):
        fields = ApplicationWriteSerializer.Meta.fields + ["status"]

    def create(self, validated_data):
        user = self.context["request"].user
        contact_ids = validated_data.pop("contact_ids", [])
        company = Company.find_or_create(user, validated_data.pop("company_name"))
        role_title = validated_data.pop("role_title")
        with transaction.atomic():
            app = create_application(
                owner=user, company=company, role_title=role_title, created_by=user.pk, modified_by=user.pk,
                **validated_data,
            )
            app.contacts.set(contact_ids)
        return app


class ApplicationUpdateSerializer(ApplicationWriteSerializer):
    """No status field: the status changes only through the status action."""

    def update(self, instance, validated_data):
        user = self.context["request"].user
        contact_ids = validated_data.pop("contact_ids", None)
        instance.company = Company.find_or_create(user, validated_data.pop("company_name"))
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.modified_by = user.pk
        instance.save()
        if contact_ids is not None:
            instance.contacts.set(contact_ids)
        return instance


class StatusActionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Status.choices)


class StatusChangeUpdateSerializer(serializers.Serializer):
    changed_at = serializers.DateTimeField()
