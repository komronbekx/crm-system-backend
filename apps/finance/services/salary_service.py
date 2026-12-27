from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from apps.attendance.models import Lesson
from apps.finance.models import Expense, ExpenseCategory, Payment, PaymentStatus
from apps.finance.models.salary import (
    PayrollStatus,
    SalaryType,
    TeacherPayroll,
    TeacherSalarySetting,
)
from apps.users.models import CustomUser, UserRole


def _month_bounds(for_month: date) -> tuple[date, date]:
    start = date(for_month.year, for_month.month, 1)
    if start.month == 12:
        end = date(start.year + 1, 1, 1)
    else:
        end = date(start.year, start.month + 1, 1)
    return start, end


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


def upsert_salary_setting(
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

    teacher = CustomUser.objects.filter(
        id=teacher_id,
        center_id=center_id,
        role=UserRole.TEACHER,
    ).first()
    if teacher is None:
        raise NotFound("O'qituvchi topilmadi.")

    setting, _ = TeacherSalarySetting.objects.update_or_create(
        teacher=teacher,
        defaults={
            "center_id": center_id,
            "salary_type": salary_type,
            "rate": rate.quantize(Decimal("0.01")),
        },
    )
    return setting


def calculate_monthly_payrolls(
    *,
    center_id: UUID,
    for_month: date,
    branch_id: UUID | None = None,
) -> tuple[int, int]:
    month_start, month_end = _month_bounds(for_month)

    settings_qs = TeacherSalarySetting.objects.filter(
        center_id=center_id,
        teacher__is_active=True,
    ).select_related("teacher")
    if branch_id is not None:
        settings_qs = settings_qs.filter(teacher__branch_id=branch_id)

    updated_count = 0
    skipped_paid = 0

    with transaction.atomic():
        for setting in settings_qs:
            existing = TeacherPayroll.objects.filter(
                center_id=center_id,
                teacher_id=setting.teacher_id,
                for_month=month_start,
            ).first()
            if existing is not None and existing.status == PayrollStatus.PAID:
                skipped_paid += 1
                continue

            lessons_count = Lesson.objects.filter(
                center_id=center_id,
                group__teacher_id=setting.teacher_id,
                lesson_date__gte=month_start,
                lesson_date__lt=month_end,
            ).count()

            payments_agg = Payment.objects.filter(
                center_id=center_id,
                enrollment__group__teacher_id=setting.teacher_id,
                status=PaymentStatus.ACTIVE,
                payment_date__gte=month_start,
                payment_date__lt=month_end,
            ).aggregate(total=Sum("amount"))
            payments_sum: Decimal = payments_agg["total"] or Decimal("0.00")

            amount = _compute_amount(
                salary_type=str(setting.salary_type),
                rate=setting.rate,
                lessons_count=lessons_count,
                payments_sum=payments_sum,
            )

            TeacherPayroll.objects.update_or_create(
                center_id=center_id,
                teacher_id=setting.teacher_id,
                for_month=month_start,
                defaults={
                    "branch_id": setting.teacher.branch_id,
                    "salary_type": setting.salary_type,
                    "rate": setting.rate,
                    "lessons_count": lessons_count,
                    "payments_sum": payments_sum,
                    "amount": amount,
                    "status": PayrollStatus.DRAFT,
                },
            )
            updated_count += 1

    return updated_count, skipped_paid


def mark_payroll_paid(
    *,
    actor: CustomUser,
    payroll_id: UUID,
) -> TeacherPayroll:
    if actor.center_id is None:
        raise ValidationError("Foydalanuvchi o'quv markazga biriktirilmagan.")

    with transaction.atomic():
        payroll = (
            TeacherPayroll.objects.select_for_update()
            .select_related("teacher")
            .filter(id=payroll_id, center_id=actor.center_id)
            .first()
        )
        if payroll is None:
            raise NotFound("Maosh yozuvi topilmadi.")
        if payroll.status == PayrollStatus.PAID:
            raise ValidationError("Bu maosh allaqachon to'langan.")

        expense = Expense.objects.create(
            center_id=actor.center_id,
            branch_id=payroll.branch_id,
            title=f"O'qituvchi maoshi: {payroll.teacher.full_name} ({payroll.for_month:%Y-%m})",
            category=ExpenseCategory.SALARY,
            amount=payroll.amount,
            expense_date=timezone.localdate(),
            note=(
                f"Stavka: {payroll.salary_type} ({payroll.rate}), "
                f"darslar: {payroll.lessons_count}, to'lovlar: {payroll.payments_sum}"
            ),
            created_by=actor,
        )
        payroll.expense = expense
        payroll.status = PayrollStatus.PAID
        payroll.paid_at = timezone.now()
        payroll.save(update_fields=["expense", "status", "paid_at", "updated_at"])

    return payroll
