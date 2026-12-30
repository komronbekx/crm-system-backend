from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db.models import QuerySet, Sum
from django.utils import timezone

from apps.attendance.models import Lesson
from apps.finance.models import Expense, ExpenseCategory, Payment, PaymentStatus
from apps.finance.models.salary import (
    PayrollStatus,
    TeacherPayroll,
    TeacherSalarySetting,
)
from apps.users.models import CustomUser, UserRole


class SalaryRepository:
    def list_active_teachers(
        self,
        *,
        center_id: UUID,
        branch_id: UUID | None = None,
    ) -> QuerySet[CustomUser]:
        qs = CustomUser.objects.filter(
            center_id=center_id,
            role=UserRole.TEACHER,
            is_active=True,
        ).order_by("full_name")
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        return qs

    def get_settings_map(self, *, center_id: UUID) -> dict[UUID, TeacherSalarySetting]:
        return {
            s.teacher_id: s
            for s in TeacherSalarySetting.objects.filter(center_id=center_id)
        }

    def list_payrolls(
        self,
        *,
        center_id: UUID,
        teacher_id: UUID | None = None,
        branch_id: UUID | None = None,
        for_month: date | None = None,
    ) -> QuerySet[TeacherPayroll]:
        qs = TeacherPayroll.objects.filter(center_id=center_id).select_related(
            "teacher"
        )
        if teacher_id is not None:
            qs = qs.filter(teacher_id=teacher_id)
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        if for_month is not None:
            qs = qs.filter(for_month=for_month)
        return qs

    def get_teacher(self, *, center_id: UUID, teacher_id: UUID) -> CustomUser | None:
        return CustomUser.objects.filter(
            id=teacher_id,
            center_id=center_id,
            role=UserRole.TEACHER,
        ).first()

    def upsert_setting(
        self,
        *,
        teacher: CustomUser,
        center_id: UUID,
        salary_type: str,
        rate: Decimal,
    ) -> TeacherSalarySetting:
        setting, _ = TeacherSalarySetting.objects.update_or_create(
            teacher=teacher,
            defaults={
                "center_id": center_id,
                "salary_type": salary_type,
                "rate": rate,
            },
        )
        return setting

    def list_active_settings(
        self,
        *,
        center_id: UUID,
        branch_id: UUID | None = None,
    ) -> QuerySet[TeacherSalarySetting]:
        qs = TeacherSalarySetting.objects.filter(
            center_id=center_id,
            teacher__is_active=True,
        ).select_related("teacher")
        if branch_id is not None:
            qs = qs.filter(teacher__branch_id=branch_id)
        return qs

    def get_payroll(
        self,
        *,
        center_id: UUID,
        teacher_id: UUID,
        for_month: date,
    ) -> TeacherPayroll | None:
        return TeacherPayroll.objects.filter(
            center_id=center_id,
            teacher_id=teacher_id,
            for_month=for_month,
        ).first()

    def get_payroll_for_update(
        self,
        *,
        payroll_id: UUID,
        center_id: UUID,
    ) -> TeacherPayroll | None:
        return (
            TeacherPayroll.objects.select_for_update()
            .select_related("teacher")
            .filter(id=payroll_id, center_id=center_id)
            .first()
        )

    def count_teacher_lessons(
        self,
        *,
        center_id: UUID,
        teacher_id: UUID,
        month_start: date,
        month_end: date,
    ) -> int:
        return Lesson.objects.filter(
            center_id=center_id,
            group__teacher_id=teacher_id,
            lesson_date__gte=month_start,
            lesson_date__lt=month_end,
        ).count()

    def sum_teacher_payments(
        self,
        *,
        center_id: UUID,
        teacher_id: UUID,
        month_start: date,
        month_end: date,
    ) -> Decimal:
        agg = Payment.objects.filter(
            center_id=center_id,
            enrollment__group__teacher_id=teacher_id,
            status=PaymentStatus.ACTIVE,
            payment_date__gte=month_start,
            payment_date__lt=month_end,
        ).aggregate(total=Sum("amount"))
        return agg["total"] or Decimal("0.00")

    def upsert_payroll(
        self,
        *,
        center_id: UUID,
        teacher_id: UUID,
        branch_id: UUID | None,
        for_month: date,
        salary_type: str,
        rate: Decimal,
        lessons_count: int,
        payments_sum: Decimal,
        amount: Decimal,
    ) -> TeacherPayroll:
        payroll, _ = TeacherPayroll.objects.update_or_create(
            center_id=center_id,
            teacher_id=teacher_id,
            for_month=for_month,
            defaults={
                "branch_id": branch_id,
                "salary_type": salary_type,
                "rate": rate,
                "lessons_count": lessons_count,
                "payments_sum": payments_sum,
                "amount": amount,
                "status": PayrollStatus.DRAFT,
            },
        )
        return payroll

    def mark_paid_with_expense(
        self,
        *,
        actor: CustomUser,
        center_id: UUID,
        payroll: TeacherPayroll,
    ) -> TeacherPayroll:
        expense = Expense.objects.create(
            center_id=center_id,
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
