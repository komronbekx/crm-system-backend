from typing import Any
from uuid import UUID

from rest_framework.exceptions import PermissionDenied

from apps.reports.repositories.search import SearchRepository
from apps.users.models import CustomUser, UserRole


def _resolve_branch_id(actor: CustomUser, raw_branch_id: str | None) -> UUID | None:
    if actor.role != UserRole.DIRECTOR:
        return actor.branch_id
    if not raw_branch_id:
        return None
    try:
        return UUID(raw_branch_id)
    except ValueError:
        return None


class SearchService:
    def __init__(self, repository: SearchRepository) -> None:
        self._repository = repository

    def search(
        self,
        *,
        actor: CustomUser,
        query: str,
        raw_branch_id: str | None = None,
    ) -> dict[str, list[dict[str, Any]]]:
        cleaned_query = query.strip()
        if len(cleaned_query) < 2:
            return {"students": [], "groups": [], "leads": [], "staff": []}
        if actor.center_id is None:
            raise PermissionDenied(
                "Markazga biriktirilmagan foydalanuvchi qidiruvdan foydalana olmaydi.",
            )

        center_id = actor.center_id
        branch_id = _resolve_branch_id(actor, raw_branch_id)
        can_manage = actor.role in (UserRole.DIRECTOR, UserRole.ADMIN)

        students = [
            {
                "id": str(s.id),
                "title": s.full_name,
                "subtitle": s.phone_number,
                "url": f"/students/{s.id}",
            }
            for s in self._repository.search_students(
                center_id=center_id,
                query=cleaned_query,
                branch_id=branch_id,
            )
        ]
        groups = [
            {
                "id": str(g.id),
                "title": g.title,
                "subtitle": f"{g.course.title} • {g.teacher.full_name}",
                "url": f"/groups/{g.id}",
            }
            for g in self._repository.search_groups(
                center_id=center_id,
                query=cleaned_query,
                branch_id=branch_id,
            )
        ]
        leads = (
            [
                {
                    "id": str(lead.id),
                    "title": lead.full_name,
                    "subtitle": f"{lead.phone_number} • {lead.get_status_display()}",
                    "url": "/leads",
                }
                for lead in self._repository.search_leads(
                    center_id=center_id,
                    query=cleaned_query,
                    branch_id=branch_id,
                )
            ]
            if can_manage
            else []
        )
        staff = (
            [
                {
                    "id": str(u.id),
                    "title": u.full_name,
                    "subtitle": f"{u.phone_number} • {u.get_role_display()}",
                    "url": "/staff",
                }
                for u in self._repository.search_staff(
                    center_id=center_id,
                    query=cleaned_query,
                    branch_id=branch_id,
                )
            ]
            if can_manage
            else []
        )
        return {
            "students": students,
            "groups": groups,
            "leads": leads,
            "staff": staff,
        }
