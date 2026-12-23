from typing import Any

from rest_framework import serializers

from apps.attendance.models import Lesson


class LessonReadSerializer(serializers.ModelSerializer[Lesson]):
    group_title = serializers.CharField(source="group.title", read_only=True)

    class Meta:
        model = Lesson
        fields = (
            "id",
            "group_id",
            "group_title",
            "lesson_date",
            "start_time",
            "end_time",
            "center_id",
            "created_at",
        )
        read_only_fields = fields


class LessonCreateSerializer(serializers.Serializer[dict[str, Any]]):
    group_id = serializers.UUIDField()
    lesson_date = serializers.DateField()
    start_time = serializers.TimeField()
    end_time = serializers.TimeField()


class LessonFilterSerializer(serializers.Serializer[dict[str, Any]]):
    group_id = serializers.UUIDField(required=False)
    lesson_date = serializers.DateField(required=False)
    branch_id = serializers.UUIDField(required=False)
