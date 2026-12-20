import uuid

from django.db import models

from apps.users.models import Center


class ExpenseCategory(models.TextChoices):
    SALARY = "salary", "Maosh"
    RENT = "rent", "Ijara"
    MARKETING = "marketing", "Reklama"
    UTILITIES = "utilities", "Kommunal"
    OTHER = "other", "Boshqa"


class Expense(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    center = models.ForeignKey(
        Center,
        on_delete=models.CASCADE,
        related_name="expenses",
    )
    branch = models.ForeignKey(
        "branches.Branch",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
    )
    title = models.CharField(max_length=160)
    category = models.CharField(
        max_length=20,
        choices=ExpenseCategory.choices,
        default=ExpenseCategory.OTHER,
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    expense_date = models.DateField()
    note = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        "users.CustomUser",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_expenses",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "expenses"
        ordering = ["-expense_date", "-created_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.amount})"
