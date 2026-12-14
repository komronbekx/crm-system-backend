import uuid
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from apps.academics.models import Enrollment
from apps.users.models import Center


class Charge(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.PROTECT,
        related_name="charges",
    )
    for_month = models.DateField()
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    description = models.TextField(blank=True, default="")
    center = models.ForeignKey(
        Center,
        on_delete=models.CASCADE,
        related_name="charges",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "charges"
        ordering = ["-for_month", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["enrollment", "for_month"],
                name="unique_enrollment_charge_month",
            )
        ]

    def __str__(self) -> str:
        return f"{self.enrollment_id} ({self.for_month}): {self.amount}"
