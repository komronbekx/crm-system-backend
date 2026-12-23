import uuid

from django.db import models

from apps.academics.models.course import Course
from apps.users.models import Center, CustomUser


class Group(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    course = models.ForeignKey(
        Course,
        on_delete=models.PROTECT,
        related_name="groups",
    )
    teacher = models.ForeignKey(
        CustomUser,
        on_delete=models.PROTECT,
        related_name="teaching_groups",
    )
    branch = models.ForeignKey(
        "branches.Branch",
        on_delete=models.PROTECT,
        related_name="groups",
        null=True,
        blank=True,
    )
    center = models.ForeignKey(
        Center,
        on_delete=models.CASCADE,
        related_name="groups",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "groups"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title
