import secrets
import uuid

from django.db import models

from apps.users.models import Center


class Student(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    full_name = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=13)
    center = models.ForeignKey(
        Center,
        on_delete=models.CASCADE,
        related_name="students",
    )
    branch = models.ForeignKey(
        "branches.Branch",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="students",
    )
    user = models.OneToOneField(
        "users.CustomUser",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="student_profile",
    )
    telegram_chat_id = models.BigIntegerField(
        null=True,
        blank=True,
        db_index=True,
    )
    telegram_link_token = models.CharField(
        max_length=64,
        unique=True,
        null=True,
        blank=True,
        db_index=True,
    )
    last_debt_reminder_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "students"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.full_name} ({self.phone_number})"

    def ensure_telegram_link_token(self) -> str:
        if not self.telegram_link_token:
            self.telegram_link_token = secrets.token_urlsafe(24)
            self.save(update_fields=["telegram_link_token"])
        return self.telegram_link_token
