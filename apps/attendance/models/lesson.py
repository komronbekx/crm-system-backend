import uuid

from django.db import models

from apps.academics.models import Group
from apps.users.models import Center


class Lesson(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        related_name="lessons",
    )
    lesson_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    center = models.ForeignKey(
        Center,
        on_delete=models.CASCADE,
        related_name="lessons",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "lessons"
        ordering = ["-lesson_date", "-start_time"]

    def __str__(self) -> str:
        return f"{self.group.title} ({self.lesson_date})"
