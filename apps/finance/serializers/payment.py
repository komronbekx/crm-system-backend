from decimal import Decimal
from typing import Any

from rest_framework import serializers

from apps.finance.models import Payment, PaymentStatus, PaymentType


class PaymentReadSerializer(serializers.ModelSerializer[Payment]):
    student_name = serializers.CharField(
        source="enrollment.student.full_name",
        read_only=True,
    )
    group_title = serializers.CharField(
        source="enrollment.group.title",
        read_only=True,
    )

    class Meta:
        model = Payment
        fields = (
            "id",
            "enrollment_id",
            "student_name",
            "group_title",
            "payment_type",
            "amount",
            "payment_date",
            "status",
            "center_id",
            "created_at",
        )
        read_only_fields = fields


class PaymentCreateSerializer(serializers.Serializer[dict[str, Any]]):
    enrollment_id = serializers.UUIDField()
    payment_type = serializers.ChoiceField(choices=PaymentType.choices)
    amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )
    payment_date = serializers.DateField()


class PaymentFilterSerializer(serializers.Serializer[dict[str, Any]]):
    enrollment_id = serializers.UUIDField(required=False)
    status = serializers.ChoiceField(choices=PaymentStatus.choices, required=False)
    payment_type = serializers.ChoiceField(choices=PaymentType.choices, required=False)
    branch_id = serializers.UUIDField(required=False)
