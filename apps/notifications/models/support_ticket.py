import uuid

from django.db import models


class SupportTicket(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_chat_id = models.BigIntegerField(unique=True, db_index=True)
    topic_id = models.BigIntegerField(unique=True, db_index=True)
    full_name = models.CharField(max_length=255, blank=True, default="")
    username = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "support_tickets"
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        label = self.full_name or str(self.user_chat_id)
        return f"{label} (topic #{self.topic_id})"
