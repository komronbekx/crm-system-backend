from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db.models import Q, QuerySet

from apps.core.repositories import BaseRepository
from apps.finance.models import Payment, PaymentStatus, PaymentType


class PaymentRepository(BaseRepository):
    model = Payment

    def list_by_center(
        self,
        *,
        center_id: UUID,
        enrollment_id: UUID | None = None,
        status: PaymentStatus | None = None,
        payment_type: PaymentType | None = None,
        branch_id: UUID | None = None,
    ) -> QuerySet[Payment]:
        qs = (
            Payment.objects.filter(center_id=center_id)
            .select_related(
                "enrollment__student",
                "enrollment__group",
                "enrollment__group__branch",
            )
            .order_by("-payment_date", "-created_at")
        )
        if enrollment_id is not None:
            qs = qs.filter(enrollment_id=enrollment_id)
        if status is not None:
            qs = qs.filter(status=status)
        if payment_type is not None:
            qs = qs.filter(payment_type=payment_type)
        if branch_id is not None:
            qs = qs.filter(enrollment__group__branch_id=branch_id)
        return qs

    def list_for_export(
        self,
        *,
        center_id: UUID,
        branch_id: UUID | None = None,
        search: str = "",
        status: str = "",
        payment_type: str = "",
        date_from: str = "",
        date_to: str = "",
    ) -> QuerySet[Payment]:
        qs = Payment.objects.filter(center_id=center_id).select_related(
            "enrollment__student",
            "enrollment__group",
        )
        if branch_id is not None:
            qs = qs.filter(enrollment__group__branch_id=branch_id)
        if search:
            qs = qs.filter(
                Q(enrollment__student__full_name__icontains=search)
                | Q(enrollment__student__phone_number__icontains=search)
            )
        if status:
            qs = qs.filter(status=status)
        if payment_type:
            qs = qs.filter(payment_type=payment_type)
        if date_from:
            qs = qs.filter(created_at__date__gte=date.fromisoformat(date_from))
        if date_to:
            qs = qs.filter(created_at__date__lte=date.fromisoformat(date_to))
        return qs.order_by("-created_at")

    def get_by_id_in_center(
        self,
        *,
        payment_id: UUID,
        center_id: UUID,
    ) -> Payment | None:
        return (
            Payment.objects.filter(id=payment_id, center_id=center_id)
            .select_related(
                "enrollment__student",
                "enrollment__group",
                "enrollment__group__branch",
            )
            .first()
        )

    def create_payment(
        self,
        *,
        center_id: UUID,
        enrollment_id: UUID,
        payment_type: PaymentType,
        amount: Decimal,
        payment_date: date,
    ) -> Payment:
        payment = Payment.objects.create(
            center_id=center_id,
            enrollment_id=enrollment_id,
            payment_type=payment_type,
            amount=amount,
            payment_date=payment_date,
            status=PaymentStatus.ACTIVE,
        )
        return Payment.objects.select_related(
            "enrollment__student",
            "enrollment__group",
            "enrollment__group__branch",
        ).get(id=payment.id)

    def cancel_payment(self, *, payment: Payment) -> Payment:
        payment.status = PaymentStatus.CANCELLED
        payment.save(update_fields=["status"])
        return payment
