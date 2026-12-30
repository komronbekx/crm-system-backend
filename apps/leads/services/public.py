import re
from typing import Any
from uuid import UUID

from rest_framework.exceptions import ValidationError

from apps.leads.repositories.public import PublicLeadRepository
from apps.users.models import Center


class PublicLeadService:
    def __init__(self, repository: PublicLeadRepository) -> None:
        self._repository = repository

    @staticmethod
    def _normalize_uz_phone(raw: str) -> str | None:
        digits = re.sub(r"\D", "", raw)
        if len(digits) == 9:
            return f"+998{digits}"
        if len(digits) == 12 and digits.startswith("998"):
            return f"+{digits}"
        return None

    @staticmethod
    def _parse_uuid(raw: Any) -> UUID | None:
        if not raw:
            return None
        try:
            return UUID(str(raw).strip())
        except ValueError:
            return None

    def get_link_info(self, center: Center) -> dict[str, str]:
        if not center.lead_api_key:
            center.save(update_fields=["lead_api_key"])
        return {
            "center_name": center.name,
            "lead_api_key": center.lead_api_key or "",
        }

    def get_form_options(self, api_key: str) -> dict[str, Any]:
        center = self._repository.get_active_center(api_key)
        courses = [
            {
                "id": str(c.id),
                "title": c.title,
                "price": str(getattr(c, "price", "") or ""),
            }
            for c in self._repository.list_courses(center)
        ]
        branches = [
            {"id": str(b.id), "name": b.name}
            for b in self._repository.list_branches(center.id)
        ]
        return {
            "center_name": center.name,
            "courses": courses,
            "branches": branches,
        }

    def submit_application(self, *, api_key: str, data: dict[str, Any]) -> None:
        center = self._repository.get_active_center(api_key)
        full_name = str(data.get("full_name", "")).strip()
        phone = self._normalize_uz_phone(str(data.get("phone_number", "")))
        note = str(data.get("note", "")).strip()[:500]

        if len(full_name) < 2:
            raise ValidationError({"detail": "Ism-familiyangizni kiriting."})
        if not phone:
            raise ValidationError(
                {"detail": "Telefon raqamni to'g'ri kiriting (+998XXXXXXXXX)."}
            )

        course_uuid = self._parse_uuid(data.get("course_id"))
        course = (
            self._repository.get_course(course_id=course_uuid, center=center)
            if course_uuid is not None
            else None
        )
        branch_uuid = self._parse_uuid(data.get("branch_id"))
        branch = (
            self._repository.get_branch(branch_id=branch_uuid, center_id=center.id)
            if branch_uuid is not None
            else None
        )

        self._repository.create_public_lead(
            center=center,
            branch=branch,
            course=course,
            full_name=full_name,
            phone_number=phone,
            note=note,
        )
