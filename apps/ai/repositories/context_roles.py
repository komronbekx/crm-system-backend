from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db.models import Count, Q, Sum

from apps.academics.models import Enrollment, EnrollmentStatus, Group
from apps.attendance.models import Attendance, AttendanceStatus, Lesson
from apps.finance.models import Charge, Payment, PaymentStatus, TeacherPayroll
from apps.gamification.models import PointTransaction
from apps.gamification.services import get_student_rank, get_student_totals
from apps.users.models import Center, CustomUser


def _calc_pct(part: int | Decimal, total: int | Decimal) -> float:
    return round(float(part) / float(total) * 100, 1) if total else 0.0


def _format_top_points(qs_rows: Any) -> list[dict[str, Any]]:
    return [
        {
            "rank": idx,
            "student": str(row["student__full_name"]),
            "points": int(row["total_points"] or 0),
        }
        for idx, row in enumerate(qs_rows, start=1)
    ]


class AiRoleContextRepository:
    def get_teacher_context(
        self,
        actor: CustomUser,
        center: Center,
        curr_start: date,
        curr_end: date,
        since_30d: date,
        month_start_dt: datetime,
    ) -> dict[str, Any]:
        groups = (
            Group.objects.filter(center=center, teacher=actor)
            .select_related("course", "branch")
            .annotate(
                active_students=Count(
                    "enrollments",
                    filter=Q(enrollments__status=EnrollmentStatus.ACTIVE),
                )
            )
        )
        group_ids = list(groups.values_list("id", flat=True))
        lessons_map = {
            r["group_id"]: r["cnt"]
            for r in Lesson.objects.filter(
                center=center,
                group_id__in=group_ids,
                lesson_date__range=(curr_start, curr_end),
            )
            .values("group_id")
            .annotate(cnt=Count("id"))
        }
        att_map: dict[UUID, dict[str, int]] = defaultdict(dict)
        for r in (
            Attendance.objects.filter(
                lesson__center=center,
                lesson__group_id__in=group_ids,
                lesson__lesson_date__gte=since_30d,
            )
            .values("lesson__group_id", "status")
            .annotate(cnt=Count("id"))
        ):
            att_map[r["lesson__group_id"]][str(r["status"])] = int(r["cnt"])

        points_qs = PointTransaction.objects.filter(
            center_id=center.id, group_id__in=group_ids
        )
        result: dict[str, Any] = {
            "teacher_groups": [
                {
                    "title": g.title,
                    "course": g.course.title if g.course_id else None,
                    "branch": g.branch.name if g.branch is not None else None,
                    "active_students": g.active_students,
                    "month_lessons": lessons_map.get(g.id, 0),
                    "attendance_30d_pct": _calc_pct(
                        att_map.get(g.id, {}).get(AttendanceStatus.PRESENT, 0),
                        sum(att_map.get(g.id, {}).values()),
                    ),
                }
                for g in groups[:20]
            ],
            "teacher_top_students_month": _format_top_points(
                points_qs.filter(created_at__gte=month_start_dt)
                .values("student_id", "student__full_name")
                .annotate(total_points=Sum("points"))
                .order_by("-total_points", "student__full_name")[:10]
            ),
            "teacher_top_students_all_time": _format_top_points(
                points_qs.values("student_id", "student__full_name")
                .annotate(total_points=Sum("points"))
                .order_by("-total_points", "student__full_name")[:10]
            ),
            "active_students": Enrollment.objects.filter(
                center=center, group__teacher=actor, status=EnrollmentStatus.ACTIVE
            ).count(),
        }
        payroll = TeacherPayroll.objects.filter(
            center=center, teacher=actor, for_month=curr_start
        ).first()
        if payroll is not None:
            result["my_salary_current_month"] = {
                "salary_type": str(payroll.salary_type),
                "rate": str(payroll.rate),
                "lessons_count": payroll.lessons_count,
                "group_payments_sum": str(payroll.payments_sum),
                "amount": str(payroll.amount),
                "status": str(payroll.status),
            }
        return result

    def get_student_context(self, actor: CustomUser, center: Center) -> dict[str, Any]:
        student = getattr(actor, "student_profile", None)
        if student is None or actor.center_id is None:
            return {}
        enrollments = Enrollment.objects.filter(
            student=student, center=center
        ).select_related("group", "group__course")
        charged = Charge.objects.filter(enrollment__in=enrollments).aggregate(
            s=Sum("amount")
        )["s"] or Decimal("0")
        paid = Payment.objects.filter(
            enrollment__in=enrollments, status=PaymentStatus.ACTIVE
        ).aggregate(s=Sum("amount"))["s"] or Decimal("0")
        att_total = Attendance.objects.filter(student=student).count()
        att_present = Attendance.objects.filter(
            student=student, status=AttendanceStatus.PRESENT
        ).count()
        month_pts, all_pts = get_student_totals(
            center_id=actor.center_id, student_id=student.id
        )
        return {
            "student_summary": {
                "groups": [
                    {
                        "title": e.group.title,
                        "course": e.group.course.title if e.group.course_id else None,
                        "status": e.status,
                    }
                    for e in enrollments[:10]
                ],
                "total_charged": str(charged),
                "total_paid": str(paid),
                "debt": str(charged - paid),
                "attendance_total": att_total,
                "attendance_present": att_present,
                "attendance_pct": _calc_pct(att_present, att_total),
                "points_this_month": month_pts,
                "points_all_time": all_pts,
                "rank_this_month": get_student_rank(
                    center_id=actor.center_id, student_id=student.id, period="month"
                ),
                "rank_all_time": get_student_rank(
                    center_id=actor.center_id, student_id=student.id, period="all"
                ),
            }
        }
