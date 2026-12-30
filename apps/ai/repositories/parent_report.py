from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Count, Sum

from apps.academics.models import Enrollment, EnrollmentStatus, Student
from apps.attendance.models import Attendance, AttendanceStatus
from apps.finance.models import Charge, Payment, PaymentStatus


class ParentReportRepository:
    def get_monthly_payload(
        self,
        *,
        student: Student,
        month_str: str,
        start: date,
        end: date,
    ) -> dict[str, Any]:
        center = student.center
        center_name = getattr(center, "name", "Edulo")
        enrollments = Enrollment.objects.filter(
            student=student, center=center
        ).select_related("group", "group__course")

        active_groups = [
            f"{e.group.title} ({e.group.course.title})"
            if e.group.course_id
            else e.group.title
            for e in enrollments
            if e.status == EnrollmentStatus.ACTIVE
        ]
        att_rows = (
            Attendance.objects.filter(
                student=student,
                lesson__center=center,
                lesson__lesson_date__range=(start, end),
            )
            .values("status")
            .annotate(cnt=Count("id"))
        )
        att_counts = {str(r["status"]): int(r["cnt"]) for r in att_rows}
        att_total = sum(att_counts.values())
        att_present = att_counts.get(AttendanceStatus.PRESENT, 0)

        charged = Charge.objects.filter(enrollment__in=enrollments).aggregate(
            s=Sum("amount")
        )["s"] or Decimal("0")
        paid = Payment.objects.filter(
            enrollment__in=enrollments, status=PaymentStatus.ACTIVE
        ).aggregate(s=Sum("amount"))["s"] or Decimal("0")
        month_paid = Payment.objects.filter(
            enrollment__in=enrollments,
            status=PaymentStatus.ACTIVE,
            payment_date__range=(start, end),
        ).aggregate(s=Sum("amount"))["s"] or Decimal("0")
        debt = charged - paid

        return {
            "center_name": center_name,
            "student_name": student.full_name,
            "month": month_str,
            "active_groups": active_groups,
            "attendance_total_lessons": att_total,
            "attendance_present": att_present,
            "attendance_unexcused_absent": att_counts.get(
                AttendanceStatus.ABSENT_UNEXCUSED, 0
            ),
            "attendance_pct": round(att_present / att_total * 100, 1)
            if att_total
            else 0.0,
            "paid_this_month_uzs": int(month_paid),
            "remaining_debt_uzs": int(debt) if debt > Decimal("0") else 0,
        }
