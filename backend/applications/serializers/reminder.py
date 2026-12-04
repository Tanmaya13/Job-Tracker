from drf_spectacular.utils import extend_schema_field, inline_serializer
from rest_framework import serializers

from applications.models import Application, Reminder
from jobtracker.constants import APPLICATION_NOT_FOUND_MESSAGE
from jobtracker.scoping import owned_by


REMINDER_ORDER_CHOICES = ["due_at", "modified_on"]


class ReminderFilterSerializer(serializers.Serializer):
    # No min_value on page/page_size: GenericFilterApi answers bad paging with its own message.
    state = serializers.ChoiceField(choices=["overdue", "upcoming", "done"], required=False)
    application_id = serializers.IntegerField(required=False)
    page = serializers.IntegerField(required=False)
    page_size = serializers.IntegerField(required=False)
    order_by = serializers.ChoiceField(choices=REMINDER_ORDER_CHOICES, required=False)
    order_type = serializers.ChoiceField(choices=["asc", "desc"], required=False)


class ReminderReadSerializer(serializers.ModelSerializer):
    application = serializers.SerializerMethodField()

    class Meta:
        model = Reminder
        fields = ["id", "application", "title", "due_at", "done"]

    @extend_schema_field(inline_serializer("ReminderApplication", {
        "id": serializers.IntegerField(),
        "company_name": serializers.CharField(),
        "role_title": serializers.CharField(),
    }, allow_null=True))
    def get_application(self, obj):
        if obj.application is None:
            return None
        return {"id": obj.application_id, "company_name": obj.application.company.name,
                "role_title": obj.application.role_title}


class ReminderCreateUpdateSerializer(serializers.ModelSerializer):
    # Null or missing on create = a standalone reminder; missing on update keeps the current application.
    application_id = serializers.IntegerField(required=False, allow_null=True)

    class Meta:
        model = Reminder
        fields = ["application_id", "title", "due_at", "done"]

    def validate_application_id(self, value):
        user = self.context["request"].user
        if value is not None and not owned_by(Application.objects.filter(pk=value), user).exists():
            raise serializers.ValidationError(APPLICATION_NOT_FOUND_MESSAGE)
        return value

    def create(self, validated_data):
        user = self.context["request"].user
        return Reminder.objects.create(owner=user, created_by=user.pk, modified_by=user.pk, **validated_data)

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.modified_by = self.context["request"].user.pk
        instance.save()
        return instance
