from rest_framework import serializers

from applications.models import Resume
from jobtracker.constants import RESUME_EXTENSION_MESSAGE

RESUME_EXTENSIONS = (".pdf", ".doc", ".docx")
RESUME_ORDER_CHOICES = ["label", "uploaded_on"]


class ResumeFilterSerializer(serializers.Serializer):
    # No min_value on page/page_size: GenericFilterApi answers bad paging with its own message.
    label = serializers.CharField(required=False, allow_blank=True)
    page = serializers.IntegerField(required=False)
    page_size = serializers.IntegerField(required=False)
    order_by = serializers.ChoiceField(choices=RESUME_ORDER_CHOICES, required=False)
    order_type = serializers.ChoiceField(choices=["asc", "desc"], required=False)


class ResumeReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resume
        fields = ["id", "label", "uploaded_on"]


class ResumeCreateSerializer(serializers.ModelSerializer):
    """Upload: label and file (multipart). The owner is set by the view before the file is saved."""

    class Meta:
        model = Resume
        fields = ["label", "file"]

    def validate_file(self, upload):
        if not upload.name.lower().endswith(RESUME_EXTENSIONS):
            raise serializers.ValidationError(RESUME_EXTENSION_MESSAGE)
        return upload

    def create(self, validated_data):
        user = self.context["request"].user
        # owner must be on the row before the file is stored: the upload path uses owner_id.
        return Resume.objects.create(owner=user, created_by=user.pk, modified_by=user.pk, **validated_data)


class ResumeUpdateSerializer(serializers.ModelSerializer):
    """Rename only; the stored file never changes."""

    class Meta:
        model = Resume
        fields = ["label"]

    def update(self, instance, validated_data):
        instance.label = validated_data["label"]
        instance.modified_by = self.context["request"].user.pk
        instance.save()
        return instance
