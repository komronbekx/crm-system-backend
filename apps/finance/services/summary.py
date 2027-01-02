from decimal import Decimal
from uuid import UUID

from django.db.models import Count, Sum

from apps.branches.helpers import resolve_effective_branch_id
from apps.finance.repositories.debtor import DebtorRepository
from apps.finance.repositories.summary import FinanceSummaryRepository
from apps.finance.services.common import require_center_id
from apps.users.models import CustomUser


class FinanceSummaryService:
    def __init__(
        self,
        summary_repository: FinanceSummaryRepository,
        debtor_repository: DebtorRepository,
    ) -> None:
        self._summary_repository = summary_repository
        self._debtor_repository = debtor_repository

    def get_summary(
        self, *, actor: CustomUser, branch_id: UUID | None = None
    ) -> dict[str, str | int]:
        center_id = require_center_id(actor)
        effective_branch_id = resolve_effective_branch_id(
            actor=actor, requested_branch_id=branch_id
        )
        charge_count, total_charged = self._summary_repository.charge_totals(
            center_id=center_id, branch_id=effective_branch_id
        )
        payment_count, total_paid = self._summary_repository.payment_totals(
            center_id=center_id, branch_id=effective_branch_id
        )
        debtors = self._debtor_repository.list_debtors_by_center(
            center_id=center_id, branch_id=effective_branch_id
        ).aggregate(count=Count("id"), total=Sum("debt"))
        return {
            "charge_count": charge_count,
            "total_charged": str(total_charged),
            "payment_count": payment_count,
            "total_paid": str(total_paid),
            "debtor_count": debtors["count"],
            "total_debt": str(debtors["total"] or Decimal("0.00")),
        }
