from decimal import Decimal
from typing import Any

from rest_framework import serializers

from apps.academics.models import Course


class CourseReadSerializer(serializers.ModelSerializer[Course]):
    branch_name = serializers.CharField(
        source="branch.name",
        read_only=True,
        allow_null=True,
        default=None,
    )

    class Meta:
        model = Course
        fields = (
            "id",
            "title",
            "description",
            "price",
            "branch_id",
            "branch_name",
            "center_id",
            "created_at",
        )
        read_only_fields = fields


class CourseWriteSerializer(serializers.Serializer[dict[str, Any]]):
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.00"),
    )
    branch_id = serializers.UUIDField(required=False, allow_null=True, default=None)


class CourseFilterSerializer(serializers.Serializer[dict[str, Any]]):
    branch_id = serializers.UUIDField(required=False)
