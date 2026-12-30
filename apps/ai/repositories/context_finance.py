from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db.models import Count, Q, Sum

from apps.academics.models import Enrollment
from apps.finance.models import (
    Charge,
    Expense,
    Payment,
    PaymentStatus,
    PayrollStatus,
    TeacherPayroll,
    TeacherSalarySetting,
)
from apps.gamification.models import PointTransaction
from apps.users.models import Center, CustomUser, UserRole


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


class AiFinanceContextRepository:
    def get_finance(
        self,
        center: Center,
        branch_id: UUID | None,
        curr_start: date,
        curr_end: date,
        prev_start: date,
        prev_end: date,
        analytics: dict[str, Any],
    ) -> dict[str, Any]:
        enrollments = Enrollment.objects.filter(center=center)
        expenses = Expense.objects.filter(center=center)
        if branch_id is not None:
            enrollments = enrollments.filter(group__branch_id=branch_id)
            expenses = expenses.filter(branch_id=branch_id)

        total_charged = Charge.objects.filter(enrollment__in=enrollments).aggregate(
            s=Sum("amount")
        )["s"] or Decimal("0")
        total_paid = Payment.objects.filter(
            enrollment__in=enrollments, status=PaymentStatus.ACTIVE
        ).aggregate(s=Sum("amount"))["s"] or Decimal("0")
        month_rev = Payment.objects.filter(
            enrollment__in=enrollments,
            status=PaymentStatus.ACTIVE,
            payment_date__range=(curr_start, curr_end),
        ).aggregate(s=Sum("amount"))["s"] or Decimal("0")
        prev_rev = Payment.objects.filter(
            enrollment__in=enrollments,
            status=PaymentStatus.ACTIVE,
            payment_date__range=(prev_start, prev_end),
        ).aggregate(s=Sum("amount"))["s"] or Decimal("0")

        total_exp = expenses.aggregate(s=Sum("amount"))["s"] or Decimal("0")
        month_exp_qs = expenses.filter(expense_date__range=(curr_start, curr_end))
        month_exp = month_exp_qs.aggregate(s=Sum("amount"))["s"] or Decimal("0")
        profit = month_rev - month_exp

        return {
            "month_revenue": str(month_rev),
            "prev_month_revenue": str(prev_rev),
            "month_expenses": str(month_exp),
            "month_expenses_by_category": {
                str(r["category"]): str(r["s"] or Decimal("0"))
                for r in month_exp_qs.values("category").annotate(s=Sum("amount"))
            },
            "month_net_profit": str(profit),
            "month_margin_pct": _calc_pct(profit, month_rev),
            "all_time_charged": str(total_charged),
            "all_time_paid": str(total_paid),
            "all_time_expenses": str(total_exp),
            "estimated_debt": str(total_charged - total_paid),
            "revenue_trend": analytics.get("revenue_trend"),
            "top_debtors": analytics.get("top_debtors", [])[:15],
        }

    def get_salaries(
        self, center: Center, branch_id: UUID | None, curr_start: date
    ) -> dict[str, Any]:
        payrolls = TeacherPayroll.objects.filter(
            center=center, for_month=curr_start
        ).select_related("teacher")
        rates = TeacherSalarySetting.objects.filter(center=center).select_related(
            "teacher"
        )
        if branch_id is not None:
            payrolls = payrolls.filter(
                Q(teacher__branch_id=branch_id)
                | Q(teacher__groups__branch_id=branch_id)
            ).distinct()
            rates = rates.filter(teacher__branch_id=branch_id)

        total = sum((p.amount for p in payrolls), Decimal("0"))
        paid = sum(
            (p.amount for p in payrolls if p.status == PayrollStatus.PAID), Decimal("0")
        )
        return {
            "total_amount": str(total),
            "paid_amount": str(paid),
            "pending_amount": str(total - paid),
            "payrolls": [
                {
                    "teacher": p.teacher.full_name,
                    "salary_type": str(p.salary_type),
                    "rate": str(p.rate),
                    "lessons_count": p.lessons_count,
                    "group_payments_sum": str(p.payments_sum),
                    "amount": str(p.amount),
                    "status": str(p.status),
                }
                for p in payrolls.order_by("-amount")[:30]
            ],
            "configured_rates": [
                {
                    "teacher": s.teacher.full_name,
                    "salary_type": str(s.salary_type),
                    "rate": str(s.rate),
                }
                for s in rates[:30]
            ],
        }

    def get_staff(self, center: Center, branch_id: UUID | None) -> dict[str, Any]:
        staff = CustomUser.objects.filter(center=center, is_active=True).exclude(
            role=UserRole.STUDENT
        )
        if branch_id is not None:
            staff = staff.filter(Q(branch_id=branch_id) | Q(role=UserRole.DIRECTOR))
        return {
            "total": staff.count(),
            "by_role": {
                r["role"]: r["cnt"]
                for r in staff.values("role").annotate(cnt=Count("id"))
            },
        }

    def get_gamification(
        self, center_id: UUID, branch_id: UUID | None, month_start_dt: datetime
    ) -> dict[str, Any]:
        qs = PointTransaction.objects.filter(center_id=center_id)
        if branch_id is not None:
            qs = qs.filter(student__branch_id=branch_id)
        month_qs = qs.filter(created_at__gte=month_start_dt)
        return {
            "total_points_awarded_month": int(
                month_qs.aggregate(s=Sum("points"))["s"] or 0
            ),
            "total_points_awarded_all_time": int(
                qs.aggregate(s=Sum("points"))["s"] or 0
            ),
            "top_students_month": _format_top_points(
                month_qs.values("student_id", "student__full_name")
                .annotate(total_points=Sum("points"))
                .order_by("-total_points", "student__full_name")[:10]
            ),
            "top_students_all_time": _format_top_points(
                qs.values("student_id", "student__full_name")
                .annotate(total_points=Sum("points"))
                .order_by("-total_points", "student__full_name")[:10]
            ),
        }
