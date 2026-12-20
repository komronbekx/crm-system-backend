from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework.exceptions import NotFound

from apps.academics.models import Enrollment, Group
from apps.academics.services.common import require_center_id
from apps.attendance.models import Attendance, AttendanceStatus, Lesson
from apps.branches.helpers import resolve_effective_branch_id
from apps.finance.models import Charge, Payment, PaymentStatus
from apps.users.models import CustomUser


def get_group_detail(*, actor: CustomUser, group_id: UUID) -> dict[str, Any]:
    center_id = require_center_id(actor)
    effective_branch_id = resolve_effective_branch_id(
        actor=actor,
        requested_branch_id=None,
    )

    qs = Group.objects.filter(id=group_id, center_id=center_id).select_related(
        "course", "teacher", "branch"
    )
    if effective_branch_id is not None:
        qs = qs.filter(branch_id=effective_branch_id)
    group = qs.first()
    if group is None:
        raise NotFound("Guruh topilmadi.")

    enrollments = list(
        Enrollment.objects.filter(center_id=center_id, group_id=group.id)
        .select_related("student")
        .order_by("student__full_name")
    )
    enrollment_ids = [e.id for e in enrollments]

    zero = Decimal("0.00")
    charged_map: dict[UUID, Decimal] = {
        row["enrollment_id"]: row["total"]
        for row in Charge.objects.filter(
            center_id=center_id,
            enrollment_id__in=enrollment_ids,
        )
        .values("enrollment_id")
        .annotate(total=Coalesce(Sum("amount"), zero))
    }
    paid_map: dict[UUID, Decimal] = {
        row["enrollment_id"]: row["total"]
        for row in Payment.objects.filter(
            center_id=center_id,
            enrollment_id__in=enrollment_ids,
            status=PaymentStatus.ACTIVE,
        )
        .values("enrollment_id")
        .annotate(total=Coalesce(Sum("amount"), zero))
    }

    students_data: list[dict[str, Any]] = []
    total_debt = zero
    for enr in enrollments:
        charged = charged_map.get(enr.id, zero)
        paid = paid_map.get(enr.id, zero)
        debt = charged - paid
        if debt > zero:
            total_debt += debt
        students_data.append(
            {
                "enrollment_id": enr.id,
                "student_id": enr.student_id,
                "student_name": enr.student.full_name,
                "phone_number": enr.student.phone_number,
                "status": enr.status,
                "discount": enr.discount,
                "start_date": enr.start_date,
                "total_charged": charged,
                "total_paid": paid,
                "debt": debt,
            }
        )

    today = timezone.localdate()
    held_lessons_qs = Lesson.objects.filter(
        center_id=center_id,
        group_id=group.id,
        lesson_date__lte=today,
    )
    held_lesson_count = held_lessons_qs.count()

    lessons = list(
        held_lessons_qs.annotate(
            present_count=Count(
                "attendances",
                filter=Q(attendances__status=AttendanceStatus.PRESENT),
            ),
            absent_count=Count(
                "attendances",
                filter=Q(
                    attendances__status__in=[
                        AttendanceStatus.ABSENT_EXCUSED,
                        AttendanceStatus.ABSENT_UNEXCUSED,
                    ]
                ),
            ),
        ).order_by("-lesson_date", "-start_time")[:30]
    )

    att_stats = Attendance.objects.filter(
        center_id=center_id,
        lesson__group_id=group.id,
    ).aggregate(
        total=Count("id"),
        present=Count("id", filter=Q(status=AttendanceStatus.PRESENT)),
    )
    total_att: int = att_stats["total"]
    present_att: int = att_stats["present"]
    attendance_rate = (
        round((present_att / total_att) * 100, 1) if total_att > 0 else 0.0
    )

    return {
        "group": group,
        "summary": {
            "student_count": len(enrollments),
            "active_count": sum(1 for e in enrollments if e.status == "active"),
            "total_debt": total_debt,
            "lesson_count": held_lesson_count,
            "attendance_rate": attendance_rate,
        },
        "students": students_data,
        "lessons": lessons,
    }
