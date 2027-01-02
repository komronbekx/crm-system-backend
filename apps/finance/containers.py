from apps.academics.repositories import EnrollmentRepository
from apps.finance.repositories import (
    ChargeRepository,
    DebtorRepository,
    ExpenseRepository,
    PaymentRepository,
    SalaryRepository,
)
from apps.finance.repositories.summary import FinanceSummaryRepository
from apps.finance.services import (
    BulkChargeService,
    ChargeService,
    DebtorService,
    ExpenseService,
    PaymentExportService,
    PaymentService,
    SalaryService,
)
from apps.finance.services.summary import FinanceSummaryService


def get_charge_service() -> ChargeService:
    return ChargeService(
        charge_repository=ChargeRepository(),
        enrollment_repository=EnrollmentRepository(),
    )


def get_bulk_charge_service() -> BulkChargeService:
    return BulkChargeService(charge_repository=ChargeRepository())


def get_payment_service() -> PaymentService:
    return PaymentService(
        payment_repository=PaymentRepository(),
        enrollment_repository=EnrollmentRepository(),
    )


def get_payment_export_service() -> PaymentExportService:
    return PaymentExportService(repository=PaymentRepository())


def get_debtor_service() -> DebtorService:
    return DebtorService(repository=DebtorRepository())


def get_expense_service() -> ExpenseService:
    return ExpenseService(repository=ExpenseRepository())


def get_salary_service() -> SalaryService:
    return SalaryService(repository=SalaryRepository())


def get_finance_summary_service() -> FinanceSummaryService:
    return FinanceSummaryService(
        summary_repository=FinanceSummaryRepository(),
        debtor_repository=DebtorRepository(),
    )
