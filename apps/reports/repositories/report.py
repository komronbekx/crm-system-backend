from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db.models import Count, IntegerField, OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce

from apps.academics.models import Enrollment, EnrollmentStatus, Group, Student
from apps.attendance.models import Attendance, AttendanceStatus, Lesson
from apps.core.repositories import BaseRepository
from apps.finance.models import Payment, PaymentStatus, PaymentType
from apps.finance.repositories import DebtorRepository


@dataclass(frozen=True)
class DashboardReportData:
    total_students: int
    active_enrollments: int
    total_groups: int
    total_revenue: Decimal
    cash_revenue: Decimal
    card_revenue: Decimal
    total_debt: Decimal
    debtors_count: int


@dataclass(frozen=True)
class GroupReportRow:
    group_id: UUID
    group_title: str
    course_title: str
    teacher_name: str
    active_students_count: int
    lessons_count: int
    attendance_rate: Decimal


class ReportRepository(BaseRepository):
    model = Group

    def get_dashboard_data(
        self,
        *,
        center_id: UUID,
        start_date: date | None = None,
        end_date: date | None = None,
        branch_id: UUID | None = None,
    ) -> DashboardReportData:
        if branch_id is not None:
            total_students = (
                Student.objects.filter(
                    center_id=center_id,
                    enrollments__group__branch_id=branch_id,
                )
                .distinct()
                .count()
            )
        else:
            total_students = Student.objects.filter(center_id=center_id).count()

        enrollments_qs = Enrollment.objects.filter(
            center_id=center_id,
            status=EnrollmentStatus.ACTIVE,
        )
        groups_qs = Group.objects.filter(center_id=center_id)
        payments_qs = Payment.objects.filter(
            center_id=center_id,
            status=PaymentStatus.ACTIVE,
        )

        if branch_id is not None:
            enrollments_qs = enrollments_qs.filter(group__branch_id=branch_id)
            groups_qs = groups_qs.filter(branch_id=branch_id)
            payments_qs = payments_qs.filter(enrollment__group__branch_id=branch_id)

        if start_date is not None:
            payments_qs = payments_qs.filter(payment_date__gte=start_date)
        if end_date is not None:
            payments_qs = payments_qs.filter(payment_date__lte=end_date)

        active_enrollments = enrollments_qs.count()
        total_groups = groups_qs.count()

        revenue_agg = payments_qs.aggregate(
            total_revenue=Coalesce(Sum("amount"), Decimal("0.00")),
            cash_revenue=Coalesce(
                Sum("amount", filter=Q(payment_type=PaymentType.CASH)),
                Decimal("0.00"),
            ),
            card_revenue=Coalesce(
                Sum("amount", filter=Q(payment_type=PaymentType.CARD)),
                Decimal("0.00"),
            ),
        )

        debt_agg = (
            DebtorRepository()
            .list_debtors_by_center(center_id=center_id, branch_id=branch_id)
            .aggregate(
                total_debt=Coalesce(Sum("debt"), Decimal("0.00")),
                debtors_count=Count("id"),
            )
        )

        return DashboardReportData(
            total_students=total_students,
            active_enrollments=active_enrollments,
            total_groups=total_groups,
            total_revenue=revenue_agg["total_revenue"],
            cash_revenue=revenue_agg["cash_revenue"],
            card_revenue=revenue_agg["card_revenue"],
            total_debt=debt_agg["total_debt"],
            debtors_count=debt_agg["debtors_count"],
        )

    def get_groups_report(
        self,
        *,
        center_id: UUID,
        branch_id: UUID | None = None,
    ) -> list[GroupReportRow]:
        active_students_sq = (
            Enrollment.objects.filter(
                group_id=OuterRef("pk"),
                status=EnrollmentStatus.ACTIVE,
            )
            .values("group_id")
            .annotate(total=Count("id"))
            .values("total")[:1]
        )
        lessons_sq = (
            Lesson.objects.filter(group_id=OuterRef("pk"))
            .values("group_id")
            .annotate(total=Count("id"))
            .values("total")[:1]
        )
        total_att_sq = (
            Attendance.objects.filter(lesson__group_id=OuterRef("pk"))
            .values("lesson__group_id")
            .annotate(total=Count("id"))
            .values("total")[:1]
        )
        present_att_sq = (
            Attendance.objects.filter(
                lesson__group_id=OuterRef("pk"),
                status=AttendanceStatus.PRESENT,
            )
            .values("lesson__group_id")
            .annotate(total=Count("id"))
            .values("total")[:1]
        )

        groups = Group.objects.filter(center_id=center_id).select_related(
            "course",
            "teacher",
        )
        if branch_id is not None:
            groups = groups.filter(branch_id=branch_id)

        groups = groups.annotate(
            active_students_count=Coalesce(
                Subquery(active_students_sq, output_field=IntegerField()),
                Value(0),
            ),
            lessons_count=Coalesce(
                Subquery(lessons_sq, output_field=IntegerField()),
                Value(0),
            ),
            total_attendance=Coalesce(
                Subquery(total_att_sq, output_field=IntegerField()),
                Value(0),
            ),
            present_attendance=Coalesce(
                Subquery(present_att_sq, output_field=IntegerField()),
                Value(0),
            ),
        ).order_by("title")

        rows: list[GroupReportRow] = []
        for group in groups:
            total_att: int = getattr(group, "total_attendance")
            present_att: int = getattr(group, "present_attendance")
            rate = (
                (
                    Decimal(present_att) * Decimal("100.00") / Decimal(total_att)
                ).quantize(Decimal("0.01"))
                if total_att > 0
                else Decimal("0.00")
            )
            rows.append(
                GroupReportRow(
                    group_id=group.id,
                    group_title=group.title,
                    course_title=group.course.title,
                    teacher_name=group.teacher.full_name,
                    active_students_count=getattr(group, "active_students_count"),
                    lessons_count=getattr(group, "lessons_count"),
                    attendance_rate=rate,
                )
            )
        return rows
