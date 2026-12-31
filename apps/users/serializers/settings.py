from typing import Any

from rest_framework import serializers

from apps.academics.models import Student
from apps.ai.repositories import AIUsageLogRepository
from apps.ai.services.usage_limit import AIUsageLimitService
from apps.branches.models import Branch
from apps.users.models import Center, CustomUser


class ProfileUpdateSerializer(serializers.Serializer[dict[str, Any]]):
    full_name = serializers.CharField(max_length=150)


class ChangePasswordSerializer(serializers.Serializer[dict[str, Any]]):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)


class CenterSettingsSerializer(serializers.ModelSerializer[Center]):
    plan_display = serializers.CharField(source="get_plan_display", read_only=True)
    is_subscription_expired = serializers.BooleanField(read_only=True)
    lead_api_key = serializers.SerializerMethodField()
    limits = serializers.SerializerMethodField()

    class Meta:
        model = Center
        fields = (
            "id",
            "name",
            "phone_number",
            "address",
            "is_demo",
            "plan",
            "plan_display",
            "subscription_ends_at",
            "is_subscription_expired",
            "lead_api_key",
            "limits",
        )
        read_only_fields = (
            "id",
            "is_demo",
            "plan",
            "plan_display",
            "subscription_ends_at",
            "is_subscription_expired",
            "lead_api_key",
            "limits",
        )

    def get_lead_api_key(self, obj: Center) -> str:
        if not obj.lead_api_key:
            return obj.rotate_lead_api_key()
        return obj.lead_api_key

    def get_limits(self, obj: Center) -> dict[str, dict[str, int | None]]:
        ai_usage_service = AIUsageLimitService(AIUsageLogRepository())
        return {
            "branches": {
                "used": Branch.objects.filter(center_id=obj.id, is_active=True).count(),
                "limit": obj.get_limit("branches"),
            },
            "students": {
                "used": Student.objects.filter(center_id=obj.id).count(),
                "limit": obj.get_limit("students"),
            },
            "staff": {
                "used": CustomUser.objects.filter(center_id=obj.id, is_active=True)
                .exclude(role="STUDENT")
                .count(),
                "limit": obj.get_limit("staff"),
            },
            "ai_requests": {
                "used": ai_usage_service.get_monthly_usage(obj),
                "limit": obj.get_limit("ai_requests"),
            },
        }
