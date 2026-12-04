from django.contrib.auth import get_user_model
from rest_framework import serializers

from accounts.models import Invite
from accounts.services import normalise_email, user_exists_with_email
from jobtracker.constants import INVITE_EXISTS_MESSAGE

User = get_user_model()

INVITE_ORDER_CHOICES = ["email", "created_on"]
USER_ORDER_CHOICES = ["email", "date_joined", "last_login"]


class InviteFilterSerializer(serializers.Serializer):
    # No min_value on page/page_size: GenericFilterApi answers bad paging with its own message.
    email = serializers.CharField(required=False, allow_blank=True)
    page = serializers.IntegerField(required=False)
    page_size = serializers.IntegerField(required=False)
    order_by = serializers.ChoiceField(choices=INVITE_ORDER_CHOICES, required=False)
    order_type = serializers.ChoiceField(choices=["asc", "desc"], required=False)


class InviteReadSerializer(serializers.ModelSerializer):
    invited_by = serializers.SerializerMethodField()
    joined = serializers.SerializerMethodField()

    class Meta:
        model = Invite
        fields = ["id", "email", "invited_by", "joined", "created_on"]

    def get_invited_by(self, obj) -> str | None:
        return obj.invited_by.email if obj.invited_by else None

    def get_joined(self, obj) -> bool:
        """True once a user with this email exists (then the invite can't be revoked)."""
        return user_exists_with_email(obj.email)


class InviteCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invite
        fields = ["email"]
        # The model's unique check compares the raw text; validate_email checks the normalised one.
        extra_kwargs = {"email": {"validators": []}}

    def validate_email(self, value):
        email = normalise_email(value)
        if Invite.objects.filter(email=email).exists():
            raise serializers.ValidationError(INVITE_EXISTS_MESSAGE)
        return email

    def create(self, validated_data):
        user = self.context["request"].user
        return Invite.objects.create(invited_by=user, created_by=user.pk, modified_by=user.pk, **validated_data)


class UserFilterSerializer(serializers.Serializer):
    # No min_value on page/page_size: GenericFilterApi answers bad paging with its own message.
    email = serializers.CharField(required=False, allow_blank=True)
    is_active = serializers.BooleanField(required=False, allow_null=True, default=None)
    page = serializers.IntegerField(required=False)
    page_size = serializers.IntegerField(required=False)
    order_by = serializers.ChoiceField(choices=USER_ORDER_CHOICES, required=False)
    order_type = serializers.ChoiceField(choices=["asc", "desc"], required=False)


class UserReadSerializer(serializers.ModelSerializer):
    """Account facts only. Never add job data here: staff must not see other users' records."""

    class Meta:
        model = User
        fields = ["id", "email", "is_active", "date_joined", "last_login"]


class UserActiveSerializer(serializers.Serializer):
    is_active = serializers.BooleanField()


class AccountDeleteSerializer(serializers.Serializer):
    confirm_email = serializers.CharField()
