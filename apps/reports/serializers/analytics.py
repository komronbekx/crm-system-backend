from typing import Any

from rest_framework import serializers


class DashboardAnalyticsFilterSerializer(serializers.Serializer[dict[str, Any]]):
    branch_id = serializers.UUIDField(required=False, allow_null=True)


class RevenueTrendPointSerializer(serializers.Serializer[dict[str, Any]]):
    month = serializers.CharField()
    cash = serializers.DecimalField(max_digits=14, decimal_places=2)
    card = serializers.DecimalField(max_digits=14, decimal_places=2)
    total = serializers.DecimalField(max_digits=14, decimal_places=2)

    def get_fields(self) -> dict[str, serializers.Field[Any, Any, Any, Any]]:
        fields = super().get_fields()
        fields["label"] = serializers.CharField()
        return fields


class LeadsFunnelSerializer(serializers.Serializer[dict[str, Any]]):
    total = serializers.IntegerField()
    new = serializers.IntegerField()
    contacted = serializers.IntegerField()
    trial = serializers.IntegerField()
    enrolled = serializers.IntegerField()
    lost = serializers.IntegerField()
    conversion_rate = serializers.FloatField()


class TodayLessonItemSerializer(serializers.Serializer[dict[str, Any]]):
    id = serializers.UUIDField()
    group_id = serializers.UUIDField()
    group_title = serializers.CharField()
    course_title = serializers.CharField()
    teacher_name = serializers.CharField()
    start_time = serializers.CharField()
    end_time = serializers.CharField()


class TopDebtorItemSerializer(serializers.Serializer[dict[str, Any]]):
    enrollment_id = serializers.UUIDField()
    student_id = serializers.UUIDField()
    student_name = serializers.CharField()
    group_id = serializers.UUIDField()
    group_title = serializers.CharField()
    debt_amount = serializers.DecimalField(max_digits=14, decimal_places=2)


class DashboardAnalyticsSerializer(serializers.Serializer[dict[str, Any]]):
    revenue_trend = RevenueTrendPointSerializer(many=True)
    leads_funnel = LeadsFunnelSerializer()
    today_lessons = TodayLessonItemSerializer(many=True)
    top_debtors = TopDebtorItemSerializer(many=True)
