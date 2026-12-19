from decimal import Decimal
from typing import Any

from rest_framework import serializers

from apps.academics.models import Course, Enrollment, EnrollmentStatus, Group, Student
from apps.users.serializers import PHONE_VALIDATOR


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


class StudentReadSerializer(serializers.ModelSerializer[Student]):
    branch_name = serializers.CharField(
        source="branch.name",
        read_only=True,
        allow_null=True,
        default=None,
    )

    class Meta:
        model = Student
        fields = (
            "id",
            "full_name",
            "phone_number",
            "branch_id",
            "branch_name",
            "center_id",
            "created_at",
        )
        read_only_fields = fields


class StudentWriteSerializer(serializers.Serializer[dict[str, Any]]):
    full_name = serializers.CharField(max_length=255)
    phone_number = serializers.CharField(max_length=13, validators=[PHONE_VALIDATOR])
    branch_id = serializers.UUIDField(required=False, allow_null=True, default=None)


class StudentFilterSerializer(serializers.Serializer[dict[str, Any]]):
    search = serializers.CharField(required=False, allow_blank=True)
    branch_id = serializers.UUIDField(required=False)


class EnrollmentReadSerializer(serializers.ModelSerializer[Enrollment]):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    group_title = serializers.CharField(source="group.title", read_only=True)
    branch_id = serializers.UUIDField(
        source="group.branch_id",
        read_only=True,
        allow_null=True,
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
            "student_id",
            "student_name",
            "group_id",
            "group_title",
            "branch_id",
            "branch_name",
            "status",
            "discount",
            "discount_note",
            "start_date",
            "end_date",
            "center_id",
            "created_at",
        )
        read_only_fields = fields


class EnrollmentCreateSerializer(serializers.Serializer[dict[str, Any]]):
    student_id = serializers.UUIDField()
    group_id = serializers.UUIDField()
    status = serializers.ChoiceField(
        choices=EnrollmentStatus.choices,
        default=EnrollmentStatus.ACTIVE,
    )
    discount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.00"),
        default=Decimal("0.00"),
    )
    discount_note = serializers.CharField(required=False, allow_blank=True, default="")
    start_date = serializers.DateField()
    end_date = serializers.DateField(required=False, allow_null=True, default=None)


class EnrollmentUpdateSerializer(serializers.Serializer[dict[str, Any]]):
    status = serializers.ChoiceField(choices=EnrollmentStatus.choices, required=False)
    discount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.00"),
        required=False,
    )
    discount_note = serializers.CharField(required=False, allow_blank=True)
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False, allow_null=True)


class EnrollmentFilterSerializer(serializers.Serializer[dict[str, Any]]):
    group_id = serializers.UUIDField(required=False)
    student_id = serializers.UUIDField(required=False)
    status = serializers.ChoiceField(choices=EnrollmentStatus.choices, required=False)
    branch_id = serializers.UUIDField(required=False)
