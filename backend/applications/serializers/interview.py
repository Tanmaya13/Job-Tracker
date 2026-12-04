from rest_framework import serializers

from applications.models import Application, Interview
from jobtracker.constants import APPLICATION_ID_REQUIRED_MESSAGE, APPLICATION_NOT_FOUND_MESSAGE
from jobtracker.scoping import owned_by

INTERVIEW_FIELDS = ["round_name", "scheduled_at", "mode", "interviewers", "questions", "self_rating", "outcome",
                    "notes"]


class InterviewReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Interview
        fields = ["id", "application_id"] + INTERVIEW_FIELDS


class InterviewCreateUpdateSerializer(serializers.ModelSerializer):
    # application_id is set on create only; an update ignores it.
    application_id = serializers.IntegerField(required=False)

    class Meta:
        model = Interview
        fields = ["application_id"] + INTERVIEW_FIELDS

    def validate_application_id(self, value):
        user = self.context["request"].user
        if self.instance is None and not owned_by(Application.objects.filter(pk=value), user).exists():
            raise serializers.ValidationError(APPLICATION_NOT_FOUND_MESSAGE)
        return value

    def validate(self, attrs):
        if self.instance is None and "application_id" not in attrs:
            raise serializers.ValidationError({"application_id": APPLICATION_ID_REQUIRED_MESSAGE})
        return attrs

    def create(self, validated_data):
        user_id = self.context["request"].user.pk
        return Interview.objects.create(created_by=user_id, modified_by=user_id, **validated_data)

    def update(self, instance, validated_data):
        validated_data.pop("application_id", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.modified_by = self.context["request"].user.pk
        instance.save()
        return instance
