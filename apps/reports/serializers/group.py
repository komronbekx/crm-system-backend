from typing import Any

from rest_framework import serializers


class GroupReportFilterSerializer(serializers.Serializer[dict[str, Any]]):
    branch_id = serializers.UUIDField(required=False)


class GroupReportSerializer(serializers.Serializer[dict[str, Any]]):
    group_id = serializers.UUIDField()
    group_title = serializers.CharField()
    course_title = serializers.CharField()
    teacher_name = serializers.CharField()
    active_students_count = serializers.IntegerField()
    lessons_count = serializers.IntegerField()
    attendance_rate = serializers.DecimalField(max_digits=5, decimal_places=2)
