from typing import Any

from django.db import models
from rest_framework.exceptions import AuthenticationFailed

from apps.leads.models import Lead
from apps.leads.repositories.webhook import LeadWebhookRepository
from apps.users.models import Center


def _resolve_lead_choice(field_name: str, preferred: str, fallback: str) -> str:
    field = Lead._meta.get_field(field_name)
    if not isinstance(field, models.Field):
        return fallback
    choices = list(field.choices or ())
    pref_lower = preferred.lower()
    for val, _ in choices:
        if str(val).lower() == pref_lower:
            return str(val)
    for val, _ in choices:
        if str(val).lower() == fallback.lower():
            return str(val)
    return str(choices[0][0]) if choices else fallback


class LeadWebhookService:
    def __init__(self, repository: LeadWebhookRepository) -> None:
        self._repository = repository

    def create_from_webhook(self, *, api_key: str, data: dict[str, Any]) -> Lead:
        if not api_key:
            raise AuthenticationFailed("X-API-Key header talab qilinadi.")

        center = self._repository.get_active_center_by_key(api_key)
        if center is None:
            raise AuthenticationFailed("Noto'g'ri yoki faol bo'lmagan API kalit.")

        branch = self._repository.get_active_branch(
            center_id=center.id,
            branch_id=data.get("branch_id"),
        )
        course = (
            self._repository.get_course(course_id=data["course_id"], center=center)
            if data.get("course_id")
            else None
        )
        return self._repository.create_lead(
            center=center,
            branch=branch,
            course=course,
            full_name=str(data["full_name"]).strip(),
            phone_number=str(data["phone_number"]).strip(),
            status=_resolve_lead_choice("status", "new", "new"),
            source=_resolve_lead_choice(
                "source", str(data.get("source", "website")), "website"
            ),
            note=str(data.get("note", "")).strip(),
        )

    def regenerate_api_key(self, center: Center) -> str:
        return center.rotate_lead_api_key()
