from uuid import UUID

from django.db.models import Q

from apps.academics.models import Group, Student
from apps.leads.models import Lead
from apps.users.models import CustomUser, UserRole


class SearchRepository:
    def search_students(
        self,
        *,
        center_id: UUID,
        query: str,
        branch_id: UUID | None = None,
        limit: int = 5,
    ) -> list[Student]:
        qs = Student.objects.filter(center_id=center_id).filter(
            Q(full_name__icontains=query) | Q(phone_number__icontains=query),
        )
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        return list(qs.order_by("full_name")[:limit])

    def search_groups(
        self,
        *,
        center_id: UUID,
        query: str,
        branch_id: UUID | None = None,
        limit: int = 5,
    ) -> list[Group]:
        qs = (
            Group.objects.filter(center_id=center_id)
            .select_related("course", "teacher")
            .filter(Q(title__icontains=query) | Q(course__title__icontains=query))
        )
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        return list(qs.order_by("title")[:limit])

    def search_leads(
        self,
        *,
        center_id: UUID,
        query: str,
        branch_id: UUID | None = None,
        limit: int = 5,
    ) -> list[Lead]:
        qs = Lead.objects.filter(center_id=center_id).filter(
            Q(full_name__icontains=query) | Q(phone_number__icontains=query),
        )
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        return list(qs.order_by("-created_at")[:limit])

    def search_staff(
        self,
        *,
        center_id: UUID,
        query: str,
        branch_id: UUID | None = None,
        limit: int = 5,
    ) -> list[CustomUser]:
        qs = (
            CustomUser.objects.filter(center_id=center_id)
            .exclude(role=UserRole.STUDENT)
            .filter(Q(full_name__icontains=query) | Q(phone_number__icontains=query))
        )
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        return list(qs.order_by("full_name")[:limit])
