from decimal import Decimal
from typing import Any

from rest_framework import serializers

from apps.finance.models import Charge


class ChargeReadSerializer(serializers.ModelSerializer[Charge]):
    student_name = serializers.CharField(
        source="enrollment.student.full_name",
        read_only=True,
    )
    group_title = serializers.CharField(
        source="enrollment.group.title",
        read_only=True,
    )

    class Meta:
        model = Charge
        fields = (
            "id",
            "enrollment_id",
            "student_name",
            "group_title",
            "for_month",
            "amount",
            "description",
            "center_id",
            "created_at",
        )
        read_only_fields = fields


class ChargeCreateSerializer(serializers.Serializer[dict[str, Any]]):
    enrollment_id = serializers.UUIDField()
    for_month = serializers.DateField()
    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
        required=False,
        allow_null=True,
        default=None,
    )
    description = serializers.CharField(required=False, allow_blank=True, default="")


class ChargeFilterSerializer(serializers.Serializer[dict[str, Any]]):
    enrollment_id = serializers.UUIDField(required=False)
    for_month = serializers.DateField(required=False)
    branch_id = serializers.UUIDField(required=False)


class BulkChargeCreateSerializer(serializers.Serializer[dict[str, Any]]):
    for_month = serializers.DateField()
    description = serializers.CharField(required=False, allow_blank=True, default="")
    group_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    branch_id = serializers.UUIDField(required=False, allow_null=True, default=None)


class BulkChargeResultSerializer(serializers.Serializer[dict[str, Any]]):
    for_month = serializers.DateField()
    created_count = serializers.IntegerField()
    skipped_count = serializers.IntegerField()
