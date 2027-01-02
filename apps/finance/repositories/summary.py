from decimal import Decimal
from uuid import UUID

from django.db.models import Count, Sum

from apps.finance.models import Charge, Payment, PaymentStatus


class FinanceSummaryRepository:
    def charge_totals(
        self, *, center_id: UUID, branch_id: UUID | None
    ) -> tuple[int, Decimal]:
        qs = Charge.objects.filter(center_id=center_id)
        if branch_id is not None:
            qs = qs.filter(enrollment__group__branch_id=branch_id)
        result = qs.aggregate(count=Count("id"), total=Sum("amount"))
        return result["count"], result["total"] or Decimal("0.00")

    def payment_totals(
        self, *, center_id: UUID, branch_id: UUID | None
    ) -> tuple[int, Decimal]:
        qs = Payment.objects.filter(center_id=center_id, status=PaymentStatus.ACTIVE)
        if branch_id is not None:
            qs = qs.filter(enrollment__group__branch_id=branch_id)
        result = qs.aggregate(count=Count("id"), total=Sum("amount"))
        return result["count"], result["total"] or Decimal("0.00")
