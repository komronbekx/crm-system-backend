from rest_framework import serializers


class DashboardAnalyticsFilterSerializer(serializers.Serializer):
    branch_id = serializers.UUIDField(required=False, allow_null=True)


class RevenueTrendPointSerializer(serializers.Serializer):
    month = serializers.CharField()
    label = serializers.CharField()
    cash = serializers.DecimalField(max_digits=14, decimal_places=2)
    card = serializers.DecimalField(max_digits=14, decimal_places=2)
    total = serializers.DecimalField(max_digits=14, decimal_places=2)


class LeadsFunnelSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    new = serializers.IntegerField()
    contacted = serializers.IntegerField()
    trial = serializers.IntegerField()
    enrolled = serializers.IntegerField()
    lost = serializers.IntegerField()
    conversion_rate = serializers.FloatField()


class TodayLessonItemSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    group_id = serializers.UUIDField()
    group_title = serializers.CharField()
    course_title = serializers.CharField()
    teacher_name = serializers.CharField()
    start_time = serializers.CharField()
    end_time = serializers.CharField()


class TopDebtorItemSerializer(serializers.Serializer):
    enrollment_id = serializers.UUIDField()
    student_id = serializers.UUIDField()
    student_name = serializers.CharField()
    group_id = serializers.UUIDField()
    group_title = serializers.CharField()
    debt_amount = serializers.DecimalField(max_digits=14, decimal_places=2)


class DashboardAnalyticsSerializer(serializers.Serializer):
    revenue_trend = RevenueTrendPointSerializer(many=True)
    leads_funnel = LeadsFunnelSerializer()
    today_lessons = TodayLessonItemSerializer(many=True)
    top_debtors = TopDebtorItemSerializer(many=True)
