from typing import Any

from rest_framework import serializers

from apps.academics.models import Enrollment
from apps.academics.serializers import StudentReadSerializer
from apps.attendance.models import Attendance
from apps.finance.models import Charge, Payment


class ProfileEnrollmentSerializer(serializers.ModelSerializer[Enrollment]):
    group_title = serializers.CharField(source="group.title", read_only=True)
    course_title = serializers.CharField(source="group.course.title", read_only=True)
    teacher_name = serializers.CharField(
        source="group.teacher.full_name", read_only=True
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
            "group_id",
            "group_title",
            "course_title",
            "teacher_name",
            "branch_name",
            "status",
            "discount",
            "discount_note",
            "start_date",
            "end_date",
        )
        read_only_fields = fields


class ProfileChargeSerializer(serializers.ModelSerializer[Charge]):
    group_title = serializers.CharField(source="enrollment.group.title", read_only=True)

    class Meta:
        model = Charge
        fields = (
            "id",
            "group_title",
            "for_month",
            "amount",
            "description",
            "created_at",
        )
        read_only_fields = fields


class ProfilePaymentSerializer(serializers.ModelSerializer[Payment]):
    group_title = serializers.CharField(source="enrollment.group.title", read_only=True)

    class Meta:
        model = Payment
        fields = (
            "id",
            "group_title",
            "payment_type",
            "amount",
            "payment_date",
            "status",
            "created_at",
        )
        read_only_fields = fields


class ProfileFinanceSerializer(serializers.Serializer[dict[str, Any]]):
    total_charged = serializers.DecimalField(max_digits=12, decimal_places=2)
    total_paid = serializers.DecimalField(max_digits=12, decimal_places=2)
    debt = serializers.DecimalField(max_digits=12, decimal_places=2)
    charges = ProfileChargeSerializer(many=True)
    payments = ProfilePaymentSerializer(many=True)


class ProfileAttendanceRecordSerializer(serializers.ModelSerializer[Attendance]):
    lesson_id = serializers.UUIDField(source="lesson.id", read_only=True)
    group_title = serializers.CharField(source="lesson.group.title", read_only=True)
    lesson_date = serializers.DateField(source="lesson.lesson_date", read_only=True)
    start_time = serializers.TimeField(source="lesson.start_time", read_only=True)
    end_time = serializers.TimeField(source="lesson.end_time", read_only=True)

    class Meta:
        model = Attendance
        fields = (
            "id",
            "lesson_id",
            "group_title",
            "lesson_date",
            "start_time",
            "end_time",
            "status",
        )
        read_only_fields = fields


class ProfileAttendanceSerializer(serializers.Serializer[dict[str, Any]]):
    total_lessons = serializers.IntegerField()
    present = serializers.IntegerField()
    absent_excused = serializers.IntegerField()
    absent_unexcused = serializers.IntegerField()
    attendance_rate = serializers.FloatField()
    records = ProfileAttendanceRecordSerializer(many=True)


class StudentProfileSerializer(serializers.Serializer[dict[str, Any]]):
    has_account = serializers.BooleanField(read_only=True, default=False)
    student = StudentReadSerializer()
    enrollments = ProfileEnrollmentSerializer(many=True)
    finance = ProfileFinanceSerializer()
    attendance = ProfileAttendanceSerializer()


class StudentAccountCreateSerializer(serializers.Serializer[dict[str, Any]]):
    password = serializers.CharField(min_length=6, max_length=128, write_only=True)
