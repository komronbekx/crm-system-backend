from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db.models import Count, Q, Sum

from apps.academics.models import Course, Enrollment, EnrollmentStatus, Group, Student
from apps.attendance.models import Attendance, AttendanceStatus, Lesson
from apps.branches.models import Branch
from apps.finance.models import Charge, Payment, PaymentStatus
from apps.users.models import Center


def _calc_pct(part: int | Decimal, total: int | Decimal) -> float:
    return round(float(part) / float(total) * 100, 1) if total else 0.0


class AiAcademicsContextRepository:
    def get_branches(self, center_id: UUID) -> dict[str, Any]:
        qs = Branch.objects.filter(center_id=center_id).order_by("name")
        return {
            "total": qs.count(),
            "list": [
                {"name": b.name, "is_active": bool(getattr(b, "is_active", True))}
                for b in qs[:30]
            ],
        }

    def get_courses(self, center: Center, branch_id: UUID | None) -> dict[str, Any]:
        qs = Course.objects.filter(center=center)
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        return {
            "total": qs.count(),
            "list": [
                {"title": c.title, "price": str(getattr(c, "price", "")) or None}
                for c in qs.order_by("title")[:30]
            ],
        }

    def get_students_summary(
        self, center: Center, branch_id: UUID | None, curr_start: date, curr_end: date
    ) -> dict[str, Any]:
        students = Student.objects.filter(center=center)
        enrollments = Enrollment.objects.filter(center=center)
        if branch_id is not None:
            students = students.filter(branch_id=branch_id)
            enrollments = enrollments.filter(group__branch_id=branch_id)
        return {
            "total": students.count(),
            "active_enrollments": enrollments.filter(
                status=EnrollmentStatus.ACTIVE
            ).count(),
            "telegram_linked": students.filter(telegram_chat_id__isnull=False).count(),
            "new_this_month": students.filter(
                created_at__date__range=(curr_start, curr_end)
            ).count(),
        }

    def get_groups_and_attendance(
        self,
        center: Center,
        branch_id: UUID | None,
        curr_start: date,
        curr_end: date,
        since_30d: date,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        groups = (
            Group.objects.filter(center=center)
            .select_related("course", "teacher", "branch")
            .annotate(
                active_students=Count(
                    "enrollments",
                    filter=Q(enrollments__status=EnrollmentStatus.ACTIVE),
                )
            )
        )
        enrollments = Enrollment.objects.filter(center=center)
        lessons = Lesson.objects.filter(center=center)
        att_qs = Attendance.objects.filter(
            lesson__center=center, lesson__lesson_date__gte=since_30d
        )
        if branch_id is not None:
            groups = groups.filter(branch_id=branch_id)
            enrollments = enrollments.filter(group__branch_id=branch_id)
            lessons = lessons.filter(group__branch_id=branch_id)
            att_qs = att_qs.filter(lesson__group__branch_id=branch_id)

        charges = {
            r["enrollment__group_id"]: r["s"] or Decimal("0")
            for r in Charge.objects.filter(enrollment__in=enrollments)
            .values("enrollment__group_id")
            .annotate(s=Sum("amount"))
        }
        paid_all = {
            r["enrollment__group_id"]: r["s"] or Decimal("0")
            for r in Payment.objects.filter(
                enrollment__in=enrollments, status=PaymentStatus.ACTIVE
            )
            .values("enrollment__group_id")
            .annotate(s=Sum("amount"))
        }
        paid_month = {
            r["enrollment__group_id"]: r["s"] or Decimal("0")
            for r in Payment.objects.filter(
                enrollment__in=enrollments,
                status=PaymentStatus.ACTIVE,
                payment_date__range=(curr_start, curr_end),
            )
            .values("enrollment__group_id")
            .annotate(s=Sum("amount"))
        }
        lessons_month = {
            r["group_id"]: r["cnt"]
            for r in lessons.filter(lesson_date__range=(curr_start, curr_end))
            .values("group_id")
            .annotate(cnt=Count("id"))
        }

        group_att: dict[UUID, dict[str, int]] = defaultdict(dict)
        overall_att: dict[str, int] = defaultdict(int)
        for r in att_qs.values("lesson__group_id", "status").annotate(cnt=Count("id")):
            cnt = int(r["cnt"])
            group_att[r["lesson__group_id"]][str(r["status"])] = cnt
            overall_att[str(r["status"])] += cnt

        groups_list = [
            {
                "title": g.title,
                "course": g.course.title if g.course_id else None,
                "teacher": g.teacher.full_name if g.teacher_id else None,
                "branch": g.branch.name if g.branch is not None else None,
                "active_students": g.active_students,
                "month_revenue": str(paid_month.get(g.id, Decimal("0"))),
                "total_charged": str(charges.get(g.id, Decimal("0"))),
                "total_paid": str(paid_all.get(g.id, Decimal("0"))),
                "debt": str(
                    charges.get(g.id, Decimal("0")) - paid_all.get(g.id, Decimal("0"))
                ),
                "month_lessons": lessons_month.get(g.id, 0),
                "attendance_30d_pct": _calc_pct(
                    group_att.get(g.id, {}).get(AttendanceStatus.PRESENT, 0),
                    sum(group_att.get(g.id, {}).values()),
                ),
            }
            for g in groups.order_by("title")[:40]
        ]
        absent_rows = (
            att_qs.filter(status=AttendanceStatus.ABSENT_UNEXCUSED)
            .values("student__full_name", "lesson__group__title")
            .annotate(absences=Count("id"))
            .order_by("-absences")[:10]
        )
        total_att = sum(overall_att.values())
        return (
            {"total": groups.count(), "list": groups_list},
            {
                "total_records": total_att,
                "by_status": dict(overall_att),
                "attendance_pct": _calc_pct(
                    overall_att.get(AttendanceStatus.PRESENT, 0), total_att
                ),
                "most_absent_students": [
                    {
                        "student": r["student__full_name"],
                        "group": r["lesson__group__title"],
                        "unexcused_absences_30d": r["absences"],
                    }
                    for r in absent_rows
                ],
            },
        )
