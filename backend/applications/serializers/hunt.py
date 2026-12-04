from rest_framework import serializers

from applications.models import HuntSettings


class HuntSettingsSerializer(serializers.ModelSerializer):
    # notice_period_days >= 1 comes from the model's MinValueValidator.
    class Meta:
        model = HuntSettings
        fields = ["hunt_start_date", "resignation_date", "notice_period_days", "last_working_day_override"]
