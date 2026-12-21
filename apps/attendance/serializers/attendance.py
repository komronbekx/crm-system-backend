from typing import Any

from rest_framework import serializers

from apps.attendance.models import Attendance, AttendanceStatus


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
