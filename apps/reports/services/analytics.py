from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from apps.branches.helpers import resolve_effective_branch_id
from apps.reports.repositories.analytics import AnalyticsRepository
from apps.users.models import CustomUser

UZ_MONTHS = (
    "Yan",
    "Fev",
    "Mar",
    "Apr",
    "May",
    "Iyn",
    "Iyl",
    "Avg",
    "Sen",
    "Okt",
    "Noy",
    "Dek",
)


def _shift_month(d: date, months_delta: int) -> date:
    month_index = (d.month - 1) + months_delta
    return date(d.year + month_index // 12, month_index % 12 + 1, 1)


class AnalyticsService:
    def __init__(self, repository: AnalyticsRepository) -> None:
        self._repository = repository

    def get_dashboard_analytics(
        self,
        *,
        actor: CustomUser,
        branch_id: UUID | None = None,
    ) -> dict[str, Any]:
        if actor.center_id is None:
            raise PermissionDenied(
                "Markazga biriktirilmagan foydalanuvchi hisobotlarni ko'ra olmaydi."
            )
        center_id = actor.center_id
        effective_branch_id = resolve_effective_branch_id(
            actor=actor, requested_branch_id=branch_id
        )
        today = timezone.localdate()
        start_month = _shift_month(today, -5)

        monthly_rows = self._repository.get_monthly_revenue_rows(
            center_id=center_id,
            start_month=start_month,
            branch_id=effective_branch_id,
        )
        monthly_map = {
            (row["month"].year, row["month"].month): (row["cash"], row["card"])
            for row in monthly_rows
        }
        revenue_trend = []
        for i in range(6):
            m_date = _shift_month(start_month, i)
            cash_val, card_val = monthly_map.get(
                (m_date.year, m_date.month),
                (Decimal("0.00"), Decimal("0.00")),
            )
            revenue_trend.append(
                {
                    "month": f"{m_date.year}-{m_date.month:02d}",
                    "label": UZ_MONTHS[m_date.month - 1],
                    "cash": cash_val,
                    "card": card_val,
                    "total": cash_val + card_val,
                }
            )

        lead_counts = self._repository.get_lead_status_counts(
            center_id=center_id, branch_id=effective_branch_id
        )
        new_cnt = lead_counts.get("new", 0)
        contacted_cnt = lead_counts.get("contacted", 0)
        trial_cnt = lead_counts.get("trial", 0)
        enrolled_cnt = lead_counts.get("enrolled", 0)
        lost_cnt = lead_counts.get("lost", 0)
        total_leads = new_cnt + contacted_cnt + trial_cnt + enrolled_cnt + lost_cnt
        leads_funnel = {
            "total": total_leads,
            "new": new_cnt,
            "contacted": contacted_cnt,
            "trial": trial_cnt,
            "enrolled": enrolled_cnt,
            "lost": lost_cnt,
            "conversion_rate": (
                round((enrolled_cnt / total_leads) * 100, 1) if total_leads > 0 else 0.0
            ),
        }

        lessons = self._repository.get_today_lessons(
            center_id=center_id,
            lesson_date=today,
            branch_id=effective_branch_id,
        )
        today_lessons = [
            {
                "id": lesson.id,
                "group_id": lesson.group_id,
                "group_title": lesson.group.title,
                "course_title": lesson.group.course.title,
                "teacher_name": lesson.group.teacher.full_name,
                "start_time": lesson.start_time.strftime("%H:%M"),
                "end_time": lesson.end_time.strftime("%H:%M"),
            }
            for lesson in lessons
        ]

        charges_map = self._repository.get_charges_by_enrollment(
            center_id=center_id, branch_id=effective_branch_id
        )
        payments_map = self._repository.get_payments_by_enrollment(
            center_id=center_id, branch_id=effective_branch_id
        )
        debt_pairs = [
            (eid, charged - payments_map.get(eid, Decimal("0.00")))
            for eid, charged in charges_map.items()
            if charged - payments_map.get(eid, Decimal("0.00")) > Decimal("0.00")
        ]
        debt_pairs.sort(key=lambda item: item[1], reverse=True)
        top_pairs = debt_pairs[:5]
        enrollments_map = self._repository.get_enrollments_map(
            [item[0] for item in top_pairs]
        )
        top_debtors = [
            {
                "enrollment_id": e.id,
                "student_id": e.student_id,
                "student_name": e.student.full_name,
                "group_id": e.group_id,
                "group_title": e.group.title,
                "debt_amount": debt_amount,
            }
            for eid, debt_amount in top_pairs
            if (e := enrollments_map.get(eid)) is not None
        ]

        return {
            "revenue_trend": revenue_trend,
            "leads_funnel": leads_funnel,
            "today_lessons": today_lessons,
            "top_debtors": top_debtors,
        }


def get_dashboard_analytics(
    *,
    actor: CustomUser,
    branch_id: UUID | None = None,
) -> dict[str, Any]:
    return AnalyticsService(repository=AnalyticsRepository()).get_dashboard_analytics(
        actor=actor,
        branch_id=branch_id,
    )
