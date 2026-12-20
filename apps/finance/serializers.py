from decimal import Decimal
from typing import Any

from rest_framework import serializers

from apps.academics.models import Enrollment
from apps.finance.models import Charge, Payment, PaymentStatus, PaymentType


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


class DebtorReadSerializer(serializers.ModelSerializer[Enrollment]):
    enrollment_id = serializers.UUIDField(source="id", read_only=True)
    student_id = serializers.UUIDField(source="student.id", read_only=True)
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    phone_number = serializers.CharField(source="student.phone_number", read_only=True)
    group_id = serializers.UUIDField(source="group.id", read_only=True)
    group_title = serializers.CharField(source="group.title", read_only=True)
    total_charged = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )
    total_paid = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )
    debt = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )

    class Meta:
        model = Enrollment
        fields = (
            "enrollment_id",
            "student_id",
            "student_name",
            "phone_number",
            "group_id",
            "group_title",
            "total_charged",
            "total_paid",
            "debt",
        )
        read_only_fields = fields


class DebtorFilterSerializer(serializers.Serializer[dict[str, Any]]):
    group_id = serializers.UUIDField(required=False)
    search = serializers.CharField(required=False, allow_blank=False)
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
