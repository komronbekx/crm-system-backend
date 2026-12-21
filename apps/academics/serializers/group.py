from typing import Any

from rest_framework import serializers

from apps.academics.models import Group


class GroupReadSerializer(serializers.ModelSerializer[Group]):
    course_title = serializers.CharField(source="course.title", read_only=True)
    teacher_name = serializers.CharField(source="teacher.full_name", read_only=True)
    branch_name = serializers.CharField(
        source="branch.name",
        read_only=True,
        allow_null=True,
        default=None,
    )

    class Meta:
        model = Group
        fields = (
            "id",
            "title",
            "course_id",
            "course_title",
            "teacher_id",
            "teacher_name",
            "branch_id",
            "branch_name",
            "center_id",
            "created_at",
        )
        read_only_fields = fields


class GroupWriteSerializer(serializers.Serializer[dict[str, Any]]):
    title = serializers.CharField(max_length=255)
    course_id = serializers.UUIDField()
    teacher_id = serializers.UUIDField()
    branch_id = serializers.UUIDField(required=False, allow_null=True, default=None)


class GroupFilterSerializer(serializers.Serializer[dict[str, Any]]):
    branch_id = serializers.UUIDField(required=False)
