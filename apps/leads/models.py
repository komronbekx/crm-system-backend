import uuid

from django.db import models

from apps.core.validators import phone_validator
from apps.users.models import Center


class LeadStatus(models.TextChoices):
    NEW = "new", "Yangi"
    CONTACTED = "contacted", "Bog'lanildi"
    TRIAL = "trial", "Sinov darsida"
    ENROLLED = "enrolled", "O'quvchiga aylandi"
    LOST = "lost", "Rad etildi"


class LeadSource(models.TextChoices):
    INSTAGRAM = "instagram", "Instagram"
    TELEGRAM = "telegram", "Telegram"
    WEBSITE = "website", "Sayt"
    REFERRAL = "referral", "Tavsiya"
    WALK_IN = "walk_in", "O'zi keldi"


class Lead(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    full_name = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=13, validators=[phone_validator])
    status = models.CharField(
        max_length=20,
        choices=LeadStatus.choices,
        default=LeadStatus.NEW,
    )
    source = models.CharField(
        max_length=20,
        choices=LeadSource.choices,
        default=LeadSource.INSTAGRAM,
    )
    course = models.ForeignKey(
        "academics.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="leads",
    )
    note = models.TextField(blank=True, default="")
    center = models.ForeignKey(
        Center,
        on_delete=models.CASCADE,
        related_name="leads",
    )
    branch = models.ForeignKey(
        "branches.Branch",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="leads",
    )
    converted_student = models.ForeignKey(
        "academics.Student",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="origin_leads",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "leads"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.full_name} ({self.status})"
