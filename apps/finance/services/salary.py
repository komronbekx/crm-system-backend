from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db import transaction
from django.db.models import QuerySet
from rest_framework.exceptions import NotFound, ValidationError

from apps.finance.models.salary import (
    PayrollStatus,
    SalaryType,
    TeacherPayroll,
    TeacherSalarySetting,
)
from apps.finance.repositories.salary import SalaryRepository
from apps.finance.services.common import require_center_id
from apps.users.models import CustomUser


def parse_salary_month(raw: str) -> date:
    value = raw.strip()
    if len(value) == 7:
        value = f"{value}-01"
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValidationError("Oy formati YYYY-MM bo'lishi kerak.") from exc
    return date(parsed.year, parsed.month, 1)


class SalaryService:
    def __init__(self, repository: SalaryRepository) -> None:
        self._repository = repository

    @staticmethod
    def _month_bounds(for_month: date) -> tuple[date, date]:
        start = date(for_month.year, for_month.month, 1)
        end = (
            date(start.year + 1, 1, 1)
            if start.month == 12
            else date(start.year, start.month + 1, 1)
        )
        return start, end

    @staticmethod
    def _compute_amount(
        *,
        salary_type: str,
        rate: Decimal,
        lessons_count: int,
        payments_sum: Decimal,
    ) -> Decimal:
        if salary_type == SalaryType.FIXED:
            return rate.quantize(Decimal("0.01"))
        if salary_type == SalaryType.PER_LESSON:
            return (rate * Decimal(lessons_count)).quantize(Decimal("0.01"))
        if salary_type == SalaryType.PERCENTAGE:
            return (payments_sum * rate / Decimal("100")).quantize(Decimal("0.01"))
        return Decimal("0.00")

    def list_teacher_settings(
        self,
        *,
        center_id: UUID,
        branch_id: UUID | None = None,
    ) -> list[dict[str, Any]]:
        teachers = self._repository.list_active_teachers(
            center_id=center_id,
            branch_id=branch_id,
        )
        settings_map = self._repository.get_settings_map(center_id=center_id)
        return [
            {
                "teacher_id": str(teacher.id),
                "teacher_name": teacher.full_name,
                "salary_type": settings_map[teacher.id].salary_type
                if teacher.id in settings_map
                else None,
                "rate": str(settings_map[teacher.id].rate)
                if teacher.id in settings_map
                else None,
            }
            for teacher in teachers
        ]

    def list_payrolls(
        self,
        *,
        center_id: UUID,
        teacher_id: UUID | None = None,
        branch_id: UUID | None = None,
        month_param: str = "",
    ) -> QuerySet[TeacherPayroll]:
        for_month = parse_salary_month(month_param) if month_param else None
        return self._repository.list_payrolls(
            center_id=center_id,
            teacher_id=teacher_id,
            branch_id=branch_id,
            for_month=for_month,
        )

    def upsert_setting(
        self,
        *,
        center_id: UUID,
        teacher_id: UUID,
        salary_type: str,
        rate: Decimal,
    ) -> TeacherSalarySetting:
        if salary_type not in SalaryType.values:
            raise ValidationError("Noto'g'ri maosh turi.")
        if rate < Decimal("0"):
            raise ValidationError("Stavka manfiy bo'lishi mumkin emas.")
        if salary_type == SalaryType.PERCENTAGE and rate > Decimal("100"):
            raise ValidationError("Foiz 0 dan 100 gacha bo'lishi kerak.")

        teacher = self._repository.get_teacher(
            center_id=center_id,
            teacher_id=teacher_id,
        )
        if teacher is None:
            raise NotFound("O'qituvchi topilmadi.")
        return self._repository.upsert_setting(
            teacher=teacher,
            center_id=center_id,
            salary_type=salary_type,
            rate=rate.quantize(Decimal("0.01")),
        )

    def calculate_monthly(
        self,
        *,
        center_id: UUID,
        for_month: date,
        branch_id: UUID | None = None,
    ) -> tuple[int, int]:
        month_start, month_end = self._month_bounds(for_month)
        settings_qs = self._repository.list_active_settings(
            center_id=center_id,
            branch_id=branch_id,
        )
        updated_count = 0
        skipped_paid = 0

        with transaction.atomic():
            for setting in settings_qs:
                existing = self._repository.get_payroll(
                    center_id=center_id,
                    teacher_id=setting.teacher_id,
                    for_month=month_start,
                )
                if existing is not None and existing.status == PayrollStatus.PAID:
                    skipped_paid += 1
                    continue

                lessons_count = self._repository.count_teacher_lessons(
                    center_id=center_id,
                    teacher_id=setting.teacher_id,
                    month_start=month_start,
                    month_end=month_end,
                )
                payments_sum = self._repository.sum_teacher_payments(
                    center_id=center_id,
                    teacher_id=setting.teacher_id,
                    month_start=month_start,
                    month_end=month_end,
                )
                amount = self._compute_amount(
                    salary_type=str(setting.salary_type),
                    rate=setting.rate,
                    lessons_count=lessons_count,
                    payments_sum=payments_sum,
                )
                self._repository.upsert_payroll(
                    center_id=center_id,
                    teacher_id=setting.teacher_id,
                    branch_id=setting.teacher.branch_id,
                    for_month=month_start,
                    salary_type=str(setting.salary_type),
                    rate=setting.rate,
                    lessons_count=lessons_count,
                    payments_sum=payments_sum,
                    amount=amount,
                )
                updated_count += 1

        return updated_count, skipped_paid

    def mark_paid(self, *, actor: CustomUser, payroll_id: UUID) -> TeacherPayroll:
        center_id = require_center_id(actor)
        with transaction.atomic():
            payroll = self._repository.get_payroll_for_update(
                payroll_id=payroll_id,
                center_id=center_id,
            )
            if payroll is None:
                raise NotFound("Maosh yozuvi topilmadi.")
            if payroll.status == PayrollStatus.PAID:
                raise ValidationError("Bu maosh allaqachon to'langan.")
            return self._repository.mark_paid_with_expense(
                actor=actor,
                center_id=center_id,
                payroll=payroll,
            )
