from typing import Any

from rest_framework import serializers

from apps.academics.serializers import GroupReadSerializer
from apps.attendance.models import Lesson


class GroupDetailStudentSerializer(serializers.Serializer[dict[str, Any]]):
    enrollment_id = serializers.UUIDField()
    student_id = serializers.UUIDField()
    student_name = serializers.CharField()
    phone_number = serializers.CharField()
    status = serializers.CharField()
    discount = serializers.DecimalField(max_digits=12, decimal_places=2)
    start_date = serializers.DateField()
    total_charged = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_paid = serializers.DecimalField(max_digits=12, decimal_places=2)
    debt = serializers.DecimalField(max_digits=12, decimal_places=2)


class GroupDetailLessonSerializer(serializers.ModelSerializer[Lesson]):
    present_count = serializers.IntegerField(read_only=True)
    absent_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Lesson
        fields = (
            "id",
            "lesson_date",
            "start_time",
            "end_time",
            "present_count",
            "absent_count",
        )
        read_only_fields = fields


class GroupDetailSummarySerializer(serializers.Serializer[dict[str, Any]]):
    student_count = serializers.IntegerField()
    active_count = serializers.IntegerField()
    total_debt = serializers.DecimalField(max_digits=12, decimal_places=2)
    lesson_count = serializers.IntegerField()
    attendance_rate = serializers.FloatField()


class GroupDetailSerializer(serializers.Serializer[dict[str, Any]]):
    group = GroupReadSerializer()
    summary = GroupDetailSummarySerializer()
    students = GroupDetailStudentSerializer(many=True)
    lessons = GroupDetailLessonSerializer(many=True)
