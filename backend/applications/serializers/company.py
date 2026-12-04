from rest_framework import serializers

from applications.models import Company
from jobtracker.constants import COMPANY_NAME_EXISTS_MESSAGE
from jobtracker.scoping import owned_by


COMPANY_ORDER_CHOICES = ["name", "modified_on"]


class CompanyFilterSerializer(serializers.Serializer):
    # No min_value on page/page_size: GenericFilterApi answers bad paging with its own message.
    search = serializers.CharField(required=False, allow_blank=True)
    page = serializers.IntegerField(required=False)
    page_size = serializers.IntegerField(required=False)
    order_by = serializers.ChoiceField(choices=COMPANY_ORDER_CHOICES, required=False)
    order_type = serializers.ChoiceField(choices=["asc", "desc"], required=False)


class CompanyReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ["id", "name", "website", "notes", "created_on", "modified_on"]


class CompanyCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ["name", "website", "notes"]

    def validate_name(self, value):
        value = value.strip()
        user = self.context["request"].user
        same_name = owned_by(Company.objects.filter(name__iexact=value), user)
        if self.instance is not None:
            same_name = same_name.exclude(pk=self.instance.pk)
        if same_name.exists():
            raise serializers.ValidationError(COMPANY_NAME_EXISTS_MESSAGE)
        return value
