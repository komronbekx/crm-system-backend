from typing import Any

from rest_framework import serializers


class DashboardFilterSerializer(serializers.Serializer[dict[str, Any]]):
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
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
