from typing import Any

from rest_framework import serializers


class SalarySettingUpsertSerializer(serializers.Serializer[dict[str, Any]]):
    teacher_id = serializers.UUIDField()
    salary_type = serializers.CharField(max_length=32)
    rate = serializers.DecimalField(max_digits=12, decimal_places=2)


class PayrollCalculateSerializer(serializers.Serializer[dict[str, Any]]):
    for_month = serializers.CharField(max_length=10)
    branch_id = serializers.UUIDField(required=False, allow_null=True, default=None)
