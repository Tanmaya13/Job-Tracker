from rest_framework import serializers

from applications.models import Application, Offer
from jobtracker.constants import (APPLICATION_ID_REQUIRED_MESSAGE, APPLICATION_NOT_FOUND_MESSAGE,
                                  OFFER_EXISTS_MESSAGE)
from jobtracker.scoping import owned_by

OFFER_FIELDS = ["fixed_ctc", "variable", "joining_bonus", "esops_other", "buyout", "joining_date", "location",
                "benefits_notes", "decision_deadline"]


class OfferReadSerializer(serializers.ModelSerializer):
    total_ctc = serializers.DecimalField(max_digits=8, decimal_places=2, read_only=True)

    class Meta:
        model = Offer
        fields = ["id", "application_id"] + OFFER_FIELDS + ["total_ctc"]


class OfferCompareSerializer(OfferReadSerializer):
    company_name = serializers.CharField(source="application.company.name", read_only=True)
    role_title = serializers.CharField(source="application.role_title", read_only=True)
    is_best = serializers.BooleanField(read_only=True)
    deadline_state = serializers.ChoiceField(choices=["soon", "past", "ok"], read_only=True, allow_null=True)

    class Meta(OfferReadSerializer.Meta):
        fields = OfferReadSerializer.Meta.fields + ["company_name", "role_title", "is_best", "deadline_state"]


class OfferCreateUpdateSerializer(serializers.ModelSerializer):
    # application_id is set on create only; an update ignores it (an offer never moves to another application).
    application_id = serializers.IntegerField(required=False)

    class Meta:
        model = Offer
        fields = ["application_id"] + OFFER_FIELDS

    def validate_application_id(self, value):
        if self.instance is not None:
            return value
        if not owned_by(Application.objects.filter(pk=value), self.context["request"].user).exists():
            raise serializers.ValidationError(APPLICATION_NOT_FOUND_MESSAGE)
        if Offer.objects.filter(application_id=value).exists():
            raise serializers.ValidationError(OFFER_EXISTS_MESSAGE)
        return value

    def validate(self, attrs):
        if self.instance is None and "application_id" not in attrs:
            raise serializers.ValidationError({"application_id": APPLICATION_ID_REQUIRED_MESSAGE})
        return attrs

    def create(self, validated_data):
        user_id = self.context["request"].user.pk
        return Offer.objects.create(created_by=user_id, modified_by=user_id, **validated_data)

    def update(self, instance, validated_data):
        validated_data.pop("application_id", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.modified_by = self.context["request"].user.pk
        instance.save()
        return instance
