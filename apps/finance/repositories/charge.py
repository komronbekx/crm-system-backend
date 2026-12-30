from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db import transaction
from django.db.models import QuerySet

from apps.academics.models import Enrollment, EnrollmentStatus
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
        branch_id: UUID | None = None,
    ) -> QuerySet[Charge]:
        qs = (
            Charge.objects.filter(center_id=center_id)
            .select_related(
                "enrollment__student",
                "enrollment__group",
                "enrollment__group__branch",
            )
            .order_by("-for_month", "-created_at")
        )
        if enrollment_id is not None:
            qs = qs.filter(enrollment_id=enrollment_id)
        if for_month is not None:
            qs = qs.filter(for_month=for_month)
        if branch_id is not None:
            qs = qs.filter(enrollment__group__branch_id=branch_id)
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

    def get_active_enrollments_for_bulk(
        self,
        *,
        center_id: UUID,
        group_id: UUID | None = None,
        branch_id: UUID | None = None,
    ) -> list[Enrollment]:
        qs = Enrollment.objects.filter(
            center_id=center_id,
            status=EnrollmentStatus.ACTIVE,
        ).select_related("group__course")
        if branch_id is not None:
            qs = qs.filter(group__branch_id=branch_id)
        if group_id is not None:
            qs = qs.filter(group_id=group_id)
        return list(qs)

    def get_existing_enrollment_ids_for_month(
        self,
        *,
        center_id: UUID,
        for_month: date,
        enrollment_ids: list[UUID],
    ) -> set[UUID]:
        return set(
            Charge.objects.filter(
                center_id=center_id,
                for_month=for_month,
                enrollment_id__in=enrollment_ids,
            ).values_list("enrollment_id", flat=True)
        )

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
            "enrollment__group__branch",
        ).get(id=charge.id)

    @transaction.atomic
    def bulk_create_charges(self, charges: list[Charge]) -> None:
        if charges:
            Charge.objects.bulk_create(charges, ignore_conflicts=True)
