from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db.models import QuerySet

from apps.core.repositories import BaseRepository
from apps.finance.models import Charge


class ChargeRepository(BaseRepository):
    model = Charge

    def list_by_center(
        self,
        *,
        center_id: UUID,
        enrollment_id: UUID | None = None,
        for_month: date | None = None,
    ) -> QuerySet[Charge]:
        qs = (
            Charge.objects.filter(center_id=center_id)
            .select_related("enrollment__student", "enrollment__group")
            .order_by("-for_month", "-created_at")
        )
        if enrollment_id is not None:
            qs = qs.filter(enrollment_id=enrollment_id)
        if for_month is not None:
            qs = qs.filter(for_month=for_month)
        return qs

    def exists_for_month(
        self,
        *,
        enrollment_id: UUID,
        for_month: date,
        center_id: UUID,
    ) -> bool:
        return Charge.objects.filter(
            enrollment_id=enrollment_id,
            for_month=for_month,
            center_id=center_id,
        ).exists()

    def create_charge(
        self,
        *,
        center_id: UUID,
        enrollment_id: UUID,
        for_month: date,
        amount: Decimal,
        description: str,
    ) -> Charge:
        charge = Charge.objects.create(
            center_id=center_id,
            enrollment_id=enrollment_id,
            for_month=for_month,
            amount=amount,
            description=description,
        )
        return Charge.objects.select_related(
            "enrollment__student",
            "enrollment__group",
        ).get(id=charge.id)
