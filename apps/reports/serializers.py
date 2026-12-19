from typing import Any

from rest_framework import serializers


class DashboardFilterSerializer(serializers.Serializer[dict[str, Any]]):
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
    branch_id = serializers.UUIDField(required=False)


class GroupReportFilterSerializer(serializers.Serializer[dict[str, Any]]):
    branch_id = serializers.UUIDField(required=False)


class DashboardReportSerializer(serializers.Serializer[dict[str, Any]]):
    total_students = serializers.IntegerField()
    active_enrollments = serializers.IntegerField()
    total_groups = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=14, decimal_places=2)
    cash_revenue = serializers.DecimalField(max_digits=14, decimal_places=2)
    card_revenue = serializers.DecimalField(max_digits=14, decimal_places=2)
    total_debt = serializers.DecimalField(max_digits=14, decimal_places=2)
    debtors_count = serializers.IntegerField()


class GroupReportSerializer(serializers.Serializer[dict[str, Any]]):
    group_id = serializers.UUIDField()
    group_title = serializers.CharField()
    course_title = serializers.CharField()
    teacher_name = serializers.CharField()
    active_students_count = serializers.IntegerField()
    lessons_count = serializers.IntegerField()
    attendance_rate = serializers.DecimalField(max_digits=5, decimal_places=2)
