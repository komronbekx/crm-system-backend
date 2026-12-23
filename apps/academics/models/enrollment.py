import uuid
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from apps.academics.models.group import Group
from apps.academics.models.student import Student
from apps.users.models import Center


class EnrollmentStatus(models.TextChoices):
    ACTIVE = "active", "Faol"
    FROZEN = "frozen", "Muzlatilgan"
    LEFT = "left", "Ketgan"


class Enrollment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        Student,
        on_delete=models.PROTECT,
        related_name="enrollments",
    )
    group = models.ForeignKey(
        Group,
        on_delete=models.PROTECT,
        related_name="enrollments",
    )
    status = models.CharField(
        max_length=20,
        choices=EnrollmentStatus.choices,
        default=EnrollmentStatus.ACTIVE,
    )
    discount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    discount_note = models.TextField(blank=True, default="")
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    center = models.ForeignKey(
        Center,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "enrollments"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "group"],
                name="unique_student_group_enrollment",
            )
        ]

    def __str__(self) -> str:
        return f"{self.student.full_name} -> {self.group.title}"
