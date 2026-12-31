import secrets
from typing import Any

from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel
from apps.core.validators import phone_validator


def generate_lead_api_key() -> str:
    return f"edu_{secrets.token_urlsafe(24)}"


class PlanType(models.TextChoices):
    TRIAL = "trial", "Sinov (Trial)"
    START = "start", "Start"
    PRO = "pro", "Pro"
    BUSINESS = "business", "Business"


PLAN_LIMITS: dict[str, dict[str, int | None]] = {
    PlanType.TRIAL: {
        "branches": 2,
        "students": 50,
        "staff": 5,
        "ai_requests": 30,
    },
    PlanType.START: {
        "branches": 1,
        "students": 150,
        "staff": 5,
        "ai_requests": 0,
    },
    PlanType.PRO: {
        "branches": 3,
        "students": 600,
        "staff": None,
        "ai_requests": 500,
    },
    PlanType.BUSINESS: {
        "branches": None,
        "students": None,
        "staff": None,
        "ai_requests": 2000,
    },
}


class Center(BaseModel):
    name = models.CharField(max_length=100)
    phone_number = models.CharField(
        max_length=13,
        validators=[phone_validator],
        unique=True,
        blank=True,
        null=True,
    )
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    is_demo = models.BooleanField(default=False, db_index=True)

    plan = models.CharField(
        max_length=20,
        choices=PlanType.choices,
        default=PlanType.START,
        db_index=True,
    )
    subscription_ends_at = models.DateField(blank=True, null=True)
    lead_api_key = models.CharField(
        max_length=64,
        unique=True,
        blank=True,
        null=True,
        db_index=True,
    )

    def save(self, *args: Any, **kwargs: Any) -> None:
        if not self.lead_api_key:
            self.lead_api_key = generate_lead_api_key()
        super().save(*args, **kwargs)

    def rotate_lead_api_key(self) -> str:
        self.lead_api_key = generate_lead_api_key()
        self.save(update_fields=["lead_api_key"])
        return self.lead_api_key

    def get_limit(self, resource: str) -> int | None:
        if self.is_demo and resource == "ai_requests":
            return 20
        return PLAN_LIMITS.get(self.plan, PLAN_LIMITS[PlanType.START]).get(resource)

    @property
    def is_subscription_expired(self) -> bool:
        if self.is_demo or self.subscription_ends_at is None:
            return False
        return self.subscription_ends_at < timezone.localdate()

    def __str__(self) -> str:
        return self.name
