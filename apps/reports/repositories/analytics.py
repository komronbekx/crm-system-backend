from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce, TruncMonth

from apps.academics.models import Enrollment
from apps.attendance.models import Lesson
from apps.finance.models import Charge, Payment


class AnalyticsRepository:
    def get_monthly_revenue_rows(
        self,
        *,
        center_id: UUID,
        start_month: date,
        branch_id: UUID | None = None,
    ) -> list[dict[str, Any]]:
        qs = Payment.objects.filter(
            center_id=center_id,
            status="active",
            payment_date__gte=start_month,
        )
        if branch_id is not None:
            qs = qs.filter(enrollment__group__branch_id=branch_id)
        rows = (
            qs.annotate(month=TruncMonth("payment_date"))
            .values("month")
            .annotate(
                cash=Coalesce(
                    Sum("amount", filter=Q(payment_type="cash")),
                    Decimal("0.00"),
                ),
                card=Coalesce(
                    Sum("amount", filter=Q(payment_type="card")),
                    Decimal("0.00"),
                ),
            )
        )
        return [dict(row) for row in rows]

    def get_lead_status_counts(
        self,
        *,
        center_id: UUID,
        branch_id: UUID | None = None,
    ) -> dict[str, int]:
        from apps.leads.models import Lead

        qs = Lead.objects.filter(center_id=center_id)
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        return {
            row["status"]: int(row["cnt"])
            for row in qs.values("status").annotate(cnt=Count("id"))
        }

    def get_today_lessons(
        self,
        *,
        center_id: UUID,
        lesson_date: date,
        branch_id: UUID | None = None,
        limit: int = 8,
    ) -> list[Lesson]:
        qs = (
            Lesson.objects.filter(center_id=center_id, lesson_date=lesson_date)
            .select_related("group", "group__course", "group__teacher")
            .order_by("start_time")
        )
        if branch_id is not None:
            qs = qs.filter(group__branch_id=branch_id)
        return list(qs[:limit])

    def get_charges_by_enrollment(
        self,
        *,
        center_id: UUID,
        branch_id: UUID | None = None,
    ) -> dict[UUID, Decimal]:
        qs = Charge.objects.filter(center_id=center_id)
        if branch_id is not None:
            qs = qs.filter(enrollment__group__branch_id=branch_id)
        return {
            row["enrollment_id"]: row["total"]
            for row in qs.values("enrollment_id").annotate(
                total=Coalesce(Sum("amount"), Decimal("0.00"))
            )
        }

    def get_payments_by_enrollment(
        self,
        *,
        center_id: UUID,
        branch_id: UUID | None = None,
    ) -> dict[UUID, Decimal]:
        qs = Payment.objects.filter(center_id=center_id, status="active")
        if branch_id is not None:
            qs = qs.filter(enrollment__group__branch_id=branch_id)
        return {
            row["enrollment_id"]: row["total"]
            for row in qs.values("enrollment_id").annotate(
                total=Coalesce(Sum("amount"), Decimal("0.00"))
            )
        }

    def get_enrollments_map(self, enrollment_ids: list[UUID]) -> dict[UUID, Enrollment]:
        if not enrollment_ids:
            return {}
        return {
            e.id: e
            for e in Enrollment.objects.filter(id__in=enrollment_ids).select_related(
                "student", "group"
            )
        }
