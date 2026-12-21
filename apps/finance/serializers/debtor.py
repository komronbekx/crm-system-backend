from typing import Any

from rest_framework import serializers

from apps.academics.models import Enrollment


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
