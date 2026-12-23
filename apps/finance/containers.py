from apps.academics.repositories import EnrollmentRepository
from apps.finance.repositories import (
    ChargeRepository,
    DebtorRepository,
    PaymentRepository,
)
from apps.finance.services import ChargeService, DebtorService, PaymentService


def get_charge_service() -> ChargeService:
    return ChargeService(
        charge_repository=ChargeRepository(),
        enrollment_repository=EnrollmentRepository(),
    )


def get_payment_service() -> PaymentService:
    return PaymentService(
        payment_repository=PaymentRepository(),
        enrollment_repository=EnrollmentRepository(),
    )


def get_debtor_service() -> DebtorService:
    return DebtorService(repository=DebtorRepository())
