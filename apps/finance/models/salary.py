import uuid
from decimal import Decimal

from django.db import models

from apps.finance.models.expense import Expense
from apps.users.models import Center, CustomUser


class SalaryType(models.TextChoices):
    FIXED = "fixed", "Qat'iy oylik"
    PERCENTAGE = "percentage", "Foizli (%)"
    PER_LESSON = "per_lesson", "Dars boshiga"


class PayrollStatus(models.TextChoices):
    DRAFT = "draft", "Kutilmoqda"
    PAID = "paid", "To'langan"


class TeacherSalarySetting(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    center = models.ForeignKey(
        Center,
        on_delete=models.CASCADE,
        related_name="salary_settings",
    )
    teacher = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="salary_setting",
    )
    salary_type = models.CharField(
        max_length=20,
        choices=SalaryType.choices,
        default=SalaryType.PERCENTAGE,
    )
    rate = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "teacher_salary_settings"

    def __str__(self) -> str:
        return f"{self.teacher.full_name} — {self.salary_type} ({self.rate})"


class TeacherPayroll(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    center = models.ForeignKey(
        Center,
        on_delete=models.CASCADE,
        related_name="teacher_payrolls",
    )
    branch = models.ForeignKey(
        "branches.Branch",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teacher_payrolls",
    )
    teacher = models.ForeignKey(
        CustomUser,
        on_delete=models.PROTECT,
        related_name="payrolls",
    )
    for_month = models.DateField()
    salary_type = models.CharField(max_length=20, choices=SalaryType.choices)
    rate = models.DecimalField(max_digits=14, decimal_places=2)
    lessons_count = models.PositiveIntegerField(default=0)
    payments_sum = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    status = models.CharField(
        max_length=16,
        choices=PayrollStatus.choices,
        default=PayrollStatus.DRAFT,
    )
    expense = models.OneToOneField(
        Expense,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teacher_payroll",
    )
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "teacher_payrolls"
        ordering = ["-for_month", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["center", "teacher", "for_month"],
                name="uniq_teacher_payroll_per_month",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.teacher.full_name} — {self.for_month:%Y-%m} ({self.amount})"
