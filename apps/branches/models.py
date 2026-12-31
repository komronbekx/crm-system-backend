import uuid

from django.db import models


class Branch(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    center_id = models.UUIDField(db_index=True)
    name = models.CharField(max_length=150)
    address = models.CharField(max_length=255, blank=True, default="")
    phone_number = models.CharField(max_length=20, blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Filial"
        verbose_name_plural = "Filiallar"
        db_table = "branches"
        ordering = ("created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("center_id", "name"),
                name="unique_branch_name_per_center",
            )
        ]

    def __str__(self) -> str:
        return self.name
