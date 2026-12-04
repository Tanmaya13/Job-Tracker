from drf_spectacular.utils import extend_schema_field, inline_serializer
from rest_framework import serializers

from applications.models import Company, Contact


# Not the same list as companies, so each gets its own enum name in the API schema.
CONTACT_ORDER_CHOICES = ["name", "role", "modified_on"]


class ContactFilterSerializer(serializers.Serializer):
    # No min_value on page/page_size: GenericFilterApi answers bad paging with its own message.
    search = serializers.CharField(required=False, allow_blank=True)
    page = serializers.IntegerField(required=False)
    page_size = serializers.IntegerField(required=False)
    order_by = serializers.ChoiceField(choices=CONTACT_ORDER_CHOICES, required=False)
    order_type = serializers.ChoiceField(choices=["asc", "desc"], required=False)


class ContactReadSerializer(serializers.ModelSerializer):
    company = serializers.SerializerMethodField()

    class Meta:
        model = Contact
        fields = ["id", "name", "role", "company", "email", "phone", "linkedin_url", "notes"]

    @extend_schema_field(inline_serializer("ContactCompany", {
        "id": serializers.IntegerField(),
        "name": serializers.CharField(),
    }, allow_null=True))
    def get_company(self, obj):
        if obj.company is None:
            return None
        return {"id": obj.company_id, "name": obj.company.name}


class ContactDetailSerializer(ContactReadSerializer):
    applications = serializers.SerializerMethodField()

    class Meta(ContactReadSerializer.Meta):
        fields = ContactReadSerializer.Meta.fields + ["applications"]

    @extend_schema_field(inline_serializer("ContactApplication", {
        "id": serializers.IntegerField(),
        "company_name": serializers.CharField(),
        "role_title": serializers.CharField(),
        "status": serializers.CharField(),
    }, many=True))
    def get_applications(self, obj):
        apps = obj.application_set.select_related("company").order_by("id")
        return [{"id": app.pk, "company_name": app.company.name, "role_title": app.role_title, "status": app.status}
                for app in apps]


class ContactCreateUpdateSerializer(serializers.ModelSerializer):
    # Blank clears the company; leaving it out on update keeps the current one.
    company_name = serializers.CharField(max_length=200, required=False, allow_blank=True, write_only=True)

    class Meta:
        model = Contact
        fields = ["name", "role", "company_name", "email", "phone", "linkedin_url", "notes"]

    def _company_for(self, company_name):
        company_name = company_name.strip()
        if not company_name:
            return None
        return Company.find_or_create(self.context["request"].user, company_name)

    def create(self, validated_data):
        user = self.context["request"].user
        company = self._company_for(validated_data.pop("company_name", ""))
        return Contact.objects.create(owner=user, company=company, created_by=user.pk, modified_by=user.pk,
                                      **validated_data)

    def update(self, instance, validated_data):
        if "company_name" in validated_data:
            instance.company = self._company_for(validated_data.pop("company_name"))
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.modified_by = self.context["request"].user.pk
        instance.save()
        return instance
