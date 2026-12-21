from typing import Any
from uuid import UUID

from django.db.models import Q

from apps.academics.models import Group, Student
from apps.leads.models import Lead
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


def global_search(
    *,
    actor: CustomUser,
    query: str,
    raw_branch_id: str | None = None,
) -> dict[str, list[dict[str, Any]]]:
    cleaned_query = query.strip()
    if len(cleaned_query) < 2:
        return {"students": [], "groups": [], "leads": [], "staff": []}

    branch_id = _resolve_branch_id(actor, raw_branch_id)
    center = actor.center
    can_manage = actor.role in (UserRole.DIRECTOR, UserRole.ADMIN)

    # 1. O'quvchilar
    students_qs = Student.objects.filter(center=center).filter(
        Q(full_name__icontains=cleaned_query)
        | Q(phone_number__icontains=cleaned_query),
    )
    if branch_id is not None:
        students_qs = students_qs.filter(branch_id=branch_id)
    students = [
        {
            "id": str(s.id),
            "title": s.full_name,
            "subtitle": s.phone_number,
            "url": f"/students/{s.id}",
        }
        for s in students_qs.order_by("full_name")[:5]
    ]

    # 2. Guruhlar
    groups_qs = (
        Group.objects.filter(center=center)
        .select_related("course", "teacher")
        .filter(
            Q(title__icontains=cleaned_query)
            | Q(course__title__icontains=cleaned_query),
        )
    )
    if branch_id is not None:
        groups_qs = groups_qs.filter(branch_id=branch_id)
    groups = [
        {
            "id": str(g.id),
            "title": g.title,
            "subtitle": f"{g.course.title} • {g.teacher.full_name}",
            "url": f"/groups/{g.id}",
        }
        for g in groups_qs.order_by("title")[:5]
    ]

    # 3. Lidlar (faqat Direktor va Admin)
    leads: list[dict[str, Any]] = []
    if can_manage:
        leads_qs = Lead.objects.filter(center=center).filter(
            Q(full_name__icontains=cleaned_query)
            | Q(phone_number__icontains=cleaned_query),
        )
        if branch_id is not None:
            leads_qs = leads_qs.filter(branch_id=branch_id)
        leads = [
            {
                "id": str(lead.id),
                "title": lead.full_name,
                "subtitle": f"{lead.phone_number} • {lead.get_status_display()}",
                "url": "/leads",
            }
            for lead in leads_qs.order_by("-created_at")[:5]
        ]

    # 4. Xodimlar (faqat Direktor va Admin)
    staff: list[dict[str, Any]] = []
    if can_manage:
        staff_qs = (
            CustomUser.objects.filter(center=center)
            .exclude(role=UserRole.STUDENT)
            .filter(
                Q(full_name__icontains=cleaned_query)
                | Q(phone_number__icontains=cleaned_query),
            )
        )
        if branch_id is not None:
            staff_qs = staff_qs.filter(branch_id=branch_id)
        staff = [
            {
                "id": str(u.id),
                "title": u.full_name,
                "subtitle": f"{u.phone_number} • {u.get_role_display()}",
                "url": "/staff",
            }
            for u in staff_qs.order_by("full_name")[:5]
        ]

    return {
        "students": students,
        "groups": groups,
        "leads": leads,
        "staff": staff,
    }
