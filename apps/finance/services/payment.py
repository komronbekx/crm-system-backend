from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db import transaction
from django.db.models import QuerySet
from rest_framework.exceptions import NotFound, ValidationError

from apps.academics.repositories import EnrollmentRepository
from apps.branches.helpers import resolve_effective_branch_id
from apps.finance.models import Payment, PaymentStatus, PaymentType
from apps.finance.repositories import PaymentRepository
from apps.finance.services.common import ensure_branch_access, require_center_id
from apps.notifications.models import NotificationType
from apps.notifications.services import notify_roles
from apps.notifications.tasks import send_payment_receipt_telegram_task
from apps.users.models import CustomUser, UserRole


class PaymentService:
    def __init__(
        self,
        payment_repository: PaymentRepository,
        enrollment_repository: EnrollmentRepository,
    ) -> None:
        self._payment_repository = payment_repository
        self._enrollment_repository = enrollment_repository

    def list_payments(
        self,
        *,
        actor: CustomUser,
        enrollment_id: UUID | None = None,
        status: PaymentStatus | None = None,
        payment_type: PaymentType | None = None,
        branch_id: UUID | None = None,
    ) -> QuerySet[Payment]:
        center_id = require_center_id(actor)
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=branch_id,
        )
        return self._payment_repository.list_by_center(
            center_id=center_id,
            enrollment_id=enrollment_id,
            status=status,
            payment_type=payment_type,
            branch_id=effective_branch_id,
        )

    def create_payment(
        self,
        *,
        actor: CustomUser,
        enrollment_id: UUID,
        payment_type: PaymentType,
        amount: Decimal,
        payment_date: date,
    ) -> Payment:
        center_id = require_center_id(actor)

        if amount <= Decimal("0.00"):
            raise ValidationError(
                {
                    "amount": "To'lov summasi 0 dan katta bo'lishi kerak.",
                }
            )

        enrollment = self._enrollment_repository.get_by_id_in_center(
            enrollment_id=enrollment_id,
            center_id=center_id,
        )
        if enrollment is None:
            raise ValidationError(
                {
                    "enrollment_id": "Yozilish ushbu markazda topilmadi.",
                }
            )

        ensure_branch_access(actor, enrollment.group.branch_id)

        payment = self._payment_repository.create_payment(
            center_id=center_id,
            enrollment_id=enrollment_id,
            payment_type=payment_type,
            amount=amount,
            payment_date=payment_date,
        )

        notify_roles(
            center_id=center_id,
            roles=(UserRole.DIRECTOR, UserRole.ACCOUNTANT),
            title="Yangi to'lov qabul qilindi",
            message=f"{enrollment.student.full_name} — {amount:,.0f} so'm",
            notification_type=NotificationType.PAYMENT,
            link="/finance",
            branch_id=enrollment.group.branch_id,
            exclude_user_id=actor.id,
        )

        if enrollment.student.telegram_chat_id is not None:
            payment_id_str = str(payment.id)
            transaction.on_commit(
                lambda: send_payment_receipt_telegram_task.delay(payment_id_str)
            )

        return payment

    def cancel_payment(self, *, actor: CustomUser, payment_id: UUID) -> Payment:
        center_id = require_center_id(actor)
        payment = self._payment_repository.get_by_id_in_center(
            payment_id=payment_id,
            center_id=center_id,
        )
        if payment is None:
            raise NotFound("To'lov topilmadi.")
        ensure_branch_access(actor, payment.enrollment.group.branch_id)
        if payment.status == PaymentStatus.CANCELLED:
            raise ValidationError("Bu to'lov allaqachon bekor qilingan.")

        cancelled = self._payment_repository.cancel_payment(payment=payment)

        notify_roles(
            center_id=center_id,
            roles=(UserRole.DIRECTOR, UserRole.ACCOUNTANT),
            title="To'lov bekor qilindi",
            message=(
                f"{payment.enrollment.student.full_name} — {payment.amount:,.0f} so'm"
            ),
            notification_type=NotificationType.DEBT,
            link="/finance",
            branch_id=payment.enrollment.group.branch_id,
            exclude_user_id=actor.id,
        )

        return cancelled
