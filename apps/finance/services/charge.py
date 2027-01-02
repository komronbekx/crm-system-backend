from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db.models import QuerySet
from rest_framework.exceptions import ValidationError

from apps.academics.repositories import EnrollmentRepository
from apps.branches.helpers import resolve_effective_branch_id
from apps.finance.models import Charge
from apps.finance.repositories import ChargeRepository
from apps.finance.services.common import ensure_branch_access, require_center_id
from apps.users.models import CustomUser


class ChargeService:
    def __init__(
        self,
        charge_repository: ChargeRepository,
        enrollment_repository: EnrollmentRepository,
    ) -> None:
        self._charge_repository = charge_repository
        self._enrollment_repository = enrollment_repository

    def list_charges(
        self,
        *,
        actor: CustomUser,
        enrollment_id: UUID | None = None,
        for_month: date | None = None,
        branch_id: UUID | None = None,
    ) -> QuerySet[Charge]:
        center_id = require_center_id(actor)
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=branch_id,
        )
        normalized_month = for_month.replace(day=1) if for_month is not None else None
        return self._charge_repository.list_by_center(
            center_id=center_id,
            enrollment_id=enrollment_id,
            for_month=normalized_month,
            branch_id=effective_branch_id,
        )

    def create_charge(
        self,
        *,
        actor: CustomUser,
        enrollment_id: UUID,
        for_month: date,
        amount: Decimal | None,
        description: str,
    ) -> Charge:
        center_id = require_center_id(actor)
        normalized_month = for_month.replace(day=1)

        enrollment = self._enrollment_repository.get_by_id_in_center(
            enrollment_id=enrollment_id,
            center_id=center_id,
        )
        if enrollment is None:
            raise ValidationError(
                {"enrollment_id": "Yozilish ushbu markazda topilmadi."}
            )

        ensure_branch_access(actor, enrollment.group.branch_id)

        if self._charge_repository.exists_for_month(
            enrollment_id=enrollment_id,
            for_month=normalized_month,
            center_id=center_id,
        ):
            raise ValidationError(
                "Ushbu yozilish uchun bu oyga hisob allaqachon yozilgan."
            )

        effective_amount = (
            amount
            if amount is not None
            else max(
                Decimal("0.00"), enrollment.group.course.price - enrollment.discount
            )
        )
        if effective_amount <= Decimal("0.00"):
            raise ValidationError(
                {"amount": "Hisob summasi 0 dan katta bo'lishi kerak."}
            )

        return self._charge_repository.create_charge(
            center_id=center_id,
            enrollment_id=enrollment_id,
            for_month=normalized_month,
            amount=effective_amount,
            description=description,
        )
