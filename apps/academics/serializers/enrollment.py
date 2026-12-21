from decimal import Decimal
from typing import Any

from rest_framework import serializers

from apps.academics.models import Enrollment, EnrollmentStatus


class EnrollmentReadSerializer(serializers.ModelSerializer[Enrollment]):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    group_title = serializers.CharField(source="group.title", read_only=True)
    branch_id = serializers.UUIDField(
        source="group.branch_id",
        read_only=True,
        allow_null=True,
    )
    branch_name = serializers.CharField(
        source="group.branch.name",
        read_only=True,
        allow_null=True,
        default=None,
    )

    class Meta:
        model = Enrollment
        fields = (
            "id",
            "student_id",
            "student_name",
            "group_id",
            "group_title",
            "branch_id",
            "branch_name",
            "status",
            "discount",
            "discount_note",
            "start_date",
            "end_date",
            "center_id",
            "created_at",
        )
        read_only_fields = fields


class EnrollmentCreateSerializer(serializers.Serializer[dict[str, Any]]):
    student_id = serializers.UUIDField()
    group_id = serializers.UUIDField()
    status = serializers.ChoiceField(
        choices=EnrollmentStatus.choices,
        default=EnrollmentStatus.ACTIVE,
    )
    discount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.00"),
        default=Decimal("0.00"),
    )
    discount_note = serializers.CharField(required=False, allow_blank=True, default="")
    start_date = serializers.DateField()
    end_date = serializers.DateField(required=False, allow_null=True, default=None)


class EnrollmentUpdateSerializer(serializers.Serializer[dict[str, Any]]):
    status = serializers.ChoiceField(choices=EnrollmentStatus.choices, required=False)
    discount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.00"),
        required=False,
    )
    discount_note = serializers.CharField(required=False, allow_blank=True)
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False, allow_null=True)


class EnrollmentFilterSerializer(serializers.Serializer[dict[str, Any]]):
    group_id = serializers.UUIDField(required=False)
    student_id = serializers.UUIDField(required=False)
    status = serializers.ChoiceField(choices=EnrollmentStatus.choices, required=False)
    branch_id = serializers.UUIDField(required=False)
