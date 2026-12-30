from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from apps.branches.helpers import resolve_effective_branch_id
from apps.finance.models import Charge
from apps.finance.repositories import ChargeRepository
from apps.finance.services.common import require_center_id
from apps.users.models import CustomUser


class BulkChargeService:
    def __init__(self, charge_repository: ChargeRepository) -> None:
        self._charge_repository = charge_repository

    def generate(
        self,
        *,
        actor: CustomUser,
        for_month: date,
        description: str = "",
        group_id: UUID | None = None,
        branch_id: UUID | None = None,
    ) -> dict[str, Any]:
        center_id = require_center_id(actor)
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=branch_id,
        )
        month_start = for_month.replace(day=1)
        default_desc = (
            description.strip() or f"{month_start.strftime('%Y-%m')} oylik to'lov"
        )

        enrollments = self._charge_repository.get_active_enrollments_for_bulk(
            center_id=center_id,
            group_id=group_id,
            branch_id=effective_branch_id,
        )
        if not enrollments:
            return {"for_month": month_start, "created_count": 0, "skipped_count": 0}

        existing_ids = self._charge_repository.get_existing_enrollment_ids_for_month(
            center_id=center_id,
            for_month=month_start,
            enrollment_ids=[e.id for e in enrollments],
        )

        to_create: list[Charge] = []
        skipped_count = 0
        for enr in enrollments:
            if enr.id in existing_ids:
                skipped_count += 1
                continue
            net_amount = enr.group.course.price - enr.discount
            if net_amount <= Decimal("0.00"):
                skipped_count += 1
                continue
            to_create.append(
                Charge(
                    enrollment=enr,
                    for_month=month_start,
                    amount=net_amount,
                    description=default_desc,
                    center_id=center_id,
                )
            )

        self._charge_repository.bulk_create_charges(to_create)
        return {
            "for_month": month_start,
            "created_count": len(to_create),
            "skipped_count": skipped_count,
        }
