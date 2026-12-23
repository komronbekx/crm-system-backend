from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.academics.models import Enrollment, Student
from apps.academics.services.common import require_center_id
from apps.attendance.models import Attendance, AttendanceStatus
from apps.branches.helpers import resolve_effective_branch_id
from apps.finance.models import Charge, Payment, PaymentStatus
from apps.users.models import CustomUser, UserRole


def get_student_profile(*, actor: CustomUser, student_id: UUID) -> dict[str, Any]:
    center_id = require_center_id(actor)
    effective_branch_id = resolve_effective_branch_id(
        actor=actor,
        requested_branch_id=None,
    )

    student_qs = Student.objects.filter(
        id=student_id,
        center_id=center_id,
    ).select_related("branch")
    if effective_branch_id is not None:
        student_qs = student_qs.filter(branch_id=effective_branch_id)

    student = student_qs.first()
    if student is None:
        raise NotFound("O'quvchi topilmadi.")

    enrollments = list(
        Enrollment.objects.filter(
            center_id=center_id,
            student_id=student.id,
        )
        .select_related("group__course", "group__teacher", "group__branch")
        .order_by("-created_at")
    )

    charges_qs = (
        Charge.objects.filter(
            center_id=center_id,
            enrollment__student_id=student.id,
        )
        .select_related("enrollment__group")
        .order_by("-for_month", "-created_at")
    )
    payments_qs = (
        Payment.objects.filter(
            center_id=center_id,
            enrollment__student_id=student.id,
        )
        .select_related("enrollment__group")
        .order_by("-payment_date", "-created_at")
    )

    zero = Decimal("0.00")
    total_charged: Decimal = charges_qs.aggregate(
        total=Coalesce(Sum("amount"), zero),
    )["total"]
    total_paid: Decimal = payments_qs.filter(
        status=PaymentStatus.ACTIVE,
    ).aggregate(
        total=Coalesce(Sum("amount"), zero),
    )["total"]
    debt: Decimal = total_charged - total_paid

    attendance_qs = (
        Attendance.objects.filter(
            center_id=center_id,
            student_id=student.id,
        )
        .select_related("lesson__group")
        .order_by("-lesson__lesson_date", "-lesson__start_time")
    )
    att_stats = attendance_qs.aggregate(
        total=Count("id"),
        present=Count("id", filter=Q(status=AttendanceStatus.PRESENT)),
        absent_excused=Count("id", filter=Q(status=AttendanceStatus.ABSENT_EXCUSED)),
        absent_unexcused=Count(
            "id",
            filter=Q(status=AttendanceStatus.ABSENT_UNEXCUSED),
        ),
    )
    total_lessons: int = att_stats["total"]
    present_count: int = att_stats["present"]
    attendance_rate = (
        round((present_count / total_lessons) * 100, 1) if total_lessons > 0 else 0.0
    )

    return {
        "has_account": student.user_id is not None,
        "student": student,
        "enrollments": enrollments,
        "finance": {
            "total_charged": total_charged,
            "total_paid": total_paid,
            "debt": debt,
            "charges": list(charges_qs),
            "payments": list(payments_qs),
        },
        "attendance": {
            "total_lessons": total_lessons,
            "present": present_count,
            "absent_excused": att_stats["absent_excused"],
            "absent_unexcused": att_stats["absent_unexcused"],
            "attendance_rate": attendance_rate,
            "records": list(attendance_qs[:30]),
        },
    }


def create_student_account(
    *,
    actor: CustomUser,
    student_id: UUID,
    password: str,
) -> CustomUser:
    if actor.role not in {UserRole.DIRECTOR, UserRole.ADMIN}:
        raise PermissionDenied("Faqat Direktor yoki Admin kabinet yarata oladi.")

    center_id = require_center_id(actor)
    effective_branch_id = resolve_effective_branch_id(
        actor=actor,
        requested_branch_id=None,
    )

    student_qs = Student.objects.filter(id=student_id, center_id=center_id)
    if effective_branch_id is not None:
        student_qs = student_qs.filter(branch_id=effective_branch_id)

    student = student_qs.first()
    if student is None:
        raise NotFound("O'quvchi topilmadi.")
    if student.user_id is not None:
        raise ValidationError(
            {"detail": "Bu o'quvchida allaqachon shaxsiy kabinet mavjud."}
        )
    if CustomUser.objects.filter(phone_number=student.phone_number).exists():
        raise ValidationError(
            {"phone_number": "Bu telefon raqami bilan foydalanuvchi mavjud."}
        )

    user = CustomUser.objects.create_user(
        phone_number=student.phone_number,
        password=password,
        full_name=student.full_name,
        role=UserRole.STUDENT,
        center_id=student.center_id,
        branch_id=student.branch_id,
    )
    student.user = user
    student.save(update_fields=["user"])
    return user
