from decimal import Decimal
from typing import Any

from rest_framework import serializers

from apps.academics.models import Course, Group


class CourseReadSerializer(serializers.ModelSerializer[Course]):
    class Meta:
        model = Course
        fields = ("id", "title", "description", "price", "center_id", "created_at")
        read_only_fields = fields


class CourseWriteSerializer(serializers.Serializer[dict[str, Any]]):
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.00"),
    )


class GroupReadSerializer(serializers.ModelSerializer[Group]):
    course_title = serializers.CharField(source="course.title", read_only=True)
    teacher_name = serializers.CharField(source="teacher.full_name", read_only=True)

    class Meta:
        model = Group
        fields = (
            "id",
            "title",
            "course_id",
            "course_title",
            "teacher_id",
            "teacher_name",
            "center_id",
            "created_at",
        )
        read_only_fields = fields


class GroupWriteSerializer(serializers.Serializer[dict[str, Any]]):
    title = serializers.CharField(max_length=255)
    course_id = serializers.UUIDField()
    teacher_id = serializers.UUIDField()
