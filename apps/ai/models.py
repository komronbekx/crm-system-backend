import uuid

from django.conf import settings
from django.db import models


class AIRequestType(models.TextChoices):
    CHAT = "chat", "AI Chat"
    DASHBOARD_INSIGHTS = "dashboard_insights", "Dashboard tahlili"
    GENERATE_MESSAGE = "generate_message", "Xabar yaratish"


class AIUsageLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    center = models.ForeignKey(
        "users.Center",
        on_delete=models.CASCADE,
        related_name="ai_usage_logs",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_usage_logs",
    )
    request_type = models.CharField(
        max_length=32,
        choices=AIRequestType.choices,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "ai_usage_logs"
        verbose_name = "AI so'rov"
        verbose_name_plural = "AI so'rovlar"
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=("center", "created_at"),
                name="ai_usage_center_created_idx",
            ),
        ]

    def __str__(self) -> str:
        return (
            f"{self.center_id} | {self.request_type} | {self.created_at:%Y-%m-%d %H:%M}"
        )
