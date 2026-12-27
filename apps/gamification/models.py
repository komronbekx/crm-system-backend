import uuid

from django.db import models

from apps.users.models import Center, CustomUser


class PointReason(models.TextChoices):
    ATTENDANCE = "attendance", "Davomat"
    HOMEWORK = "homework", "Uy vazifasi"
    ACTIVITY = "activity", "Darsdagi faollik"
    EXAM = "exam", "Test / Imtihon"
    BONUS = "bonus", "Rag'batlantirish"
    PENALTY = "penalty", "Jarima"
    OTHER = "other", "Boshqa"


class PointTransaction(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    center = models.ForeignKey(
        Center,
        on_delete=models.CASCADE,
        related_name="point_transactions",
    )
    student = models.ForeignKey(
        "academics.Student",
        on_delete=models.CASCADE,
        related_name="point_transactions",
    )
    group = models.ForeignKey(
        "academics.Group",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="point_transactions",
    )
    lesson = models.ForeignKey(
        "attendance.Lesson",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="point_transactions",
    )
    points = models.IntegerField()
    reason = models.CharField(
        max_length=20,
        choices=PointReason.choices,
        default=PointReason.ACTIVITY,
    )
    note = models.CharField(max_length=255, blank=True)
    awarded_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="awarded_points",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "point_transactions"
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["center", "student", "created_at"],
                name="pt_center_student_created_idx",
            ),
            models.Index(
                fields=["center", "group", "created_at"],
                name="pt_center_group_created_idx",
            ),
        ]

    def __str__(self) -> str:
        sign = "+" if self.points >= 0 else ""
        return f"{self.student.full_name}: {sign}{self.points} ({self.reason})"
