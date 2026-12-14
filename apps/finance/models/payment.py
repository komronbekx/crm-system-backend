import uuid
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from apps.academics.models import Enrollment
from apps.users.models import Center


class PaymentType(models.TextChoices):
    CASH = "cash", "Naqd"
    CARD = "card", "Karta"


class PaymentStatus(models.TextChoices):
    ACTIVE = "active", "Faol"
    CANCELLED = "cancelled", "Bekor qilingan"


class Payment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.PROTECT,
        related_name="payments",
    )
    payment_type = models.CharField(
        max_length=20,
        choices=PaymentType.choices,
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    payment_date = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.ACTIVE,
    )
    center = models.ForeignKey(
        Center,
        on_delete=models.CASCADE,
        related_name="payments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payments"
        ordering = ["-payment_date", "-created_at"]

    def __str__(self) -> str:
        return f"{self.enrollment_id}: {self.amount} ({self.status})"
