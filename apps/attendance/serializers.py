from typing import Any

from rest_framework import serializers

from apps.attendance.models import Attendance, AttendanceStatus, Lesson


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


class AttendanceReadSerializer(serializers.ModelSerializer[Attendance]):
    student_name = serializers.CharField(source="student.full_name", read_only=True)

    class Meta:
        model = Attendance
        fields = (
            "id",
            "student_id",
            "student_name",
            "lesson_id",
            "status",
            "center_id",
            "created_at",
        )
        read_only_fields = fields


class AttendanceItemSerializer(serializers.Serializer[dict[str, Any]]):
    student_id = serializers.UUIDField()
    status = serializers.ChoiceField(choices=AttendanceStatus.choices)


class AttendanceBulkSerializer(serializers.Serializer[dict[str, Any]]):
    items = AttendanceItemSerializer(many=True)
