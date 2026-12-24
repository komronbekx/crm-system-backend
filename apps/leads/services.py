from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db import transaction
from django.db.models import Q, QuerySet
from rest_framework.exceptions import NotFound, ValidationError

from apps.academics.models import Course, Enrollment, EnrollmentStatus, Group, Student
from apps.academics.services.common import require_center_id
from apps.branches.helpers import resolve_effective_branch_id
from apps.leads.models import Lead, LeadStatus
from apps.notifications.models import NotificationType
from apps.notifications.services import notify_roles, notify_user
from apps.users.models import CustomUser, UserRole


def _parse_optional_uuid(value: object, field_name: str) -> UUID | None:
    if value is None or value == "":
        return None
    if isinstance(value, UUID):
        return value
    if isinstance(value, str):
        try:
            return UUID(value)
        except ValueError as exc:
            raise ValidationError({field_name: f"Noto'g'ri {field_name}."}) from exc
    raise ValidationError({field_name: f"Noto'g'ri {field_name}."})


def list_leads(
    *,
    actor: CustomUser,
    branch_id: UUID | None = None,
    status: str | None = None,
    search: str | None = None,
) -> QuerySet[Lead]:
    center_id = require_center_id(actor)
    effective_branch_id = resolve_effective_branch_id(
        actor=actor,
        requested_branch_id=branch_id,
    )
    qs = (
        Lead.objects.filter(center_id=center_id)
        .select_related("course", "branch")
        .order_by("-created_at")
    )
    if effective_branch_id is not None:
        qs = qs.filter(branch_id=effective_branch_id)
    if status:
        qs = qs.filter(status=status)
    if search:
        qs = qs.filter(
            Q(full_name__icontains=search) | Q(phone_number__icontains=search),
        )
    return qs


def get_lead(*, actor: CustomUser, lead_id: UUID) -> Lead:
    center_id = require_center_id(actor)
    effective_branch_id = resolve_effective_branch_id(
        actor=actor,
        requested_branch_id=None,
    )
    qs = Lead.objects.filter(id=lead_id, center_id=center_id).select_related(
        "course",
        "branch",
    )
    if effective_branch_id is not None:
        qs = qs.filter(branch_id=effective_branch_id)
    lead = qs.first()
    if lead is None:
        raise NotFound("Lid topilmadi.")
    return lead


def create_lead(*, actor: CustomUser, data: dict[str, object]) -> Lead:
    center_id = require_center_id(actor)
    requested_branch_id = _parse_optional_uuid(data.get("branch_id"), "branch_id")
    effective_branch_id = resolve_effective_branch_id(
        actor=actor,
        requested_branch_id=requested_branch_id,
    )
    course_id = _parse_optional_uuid(data.get("course_id"), "course_id")
    if (
        course_id is not None
        and not Course.objects.filter(id=course_id, center_id=center_id).exists()
    ):
        raise ValidationError({"course_id": "Kurs topilmadi."})

    lead = Lead.objects.create(
        center_id=center_id,
        branch_id=effective_branch_id,
        full_name=str(data["full_name"]),
        phone_number=str(data["phone_number"]),
        status=str(data.get("status", LeadStatus.NEW)),
        source=str(data["source"]),
        course_id=course_id,
        note=str(data.get("note", "")),
    )

    notify_roles(
        center_id=center_id,
        roles=(UserRole.DIRECTOR, UserRole.ADMIN),
        title="Yangi lid qo'shildi",
        message=f"{lead.full_name} ({lead.phone_number})",
        notification_type=NotificationType.LEAD,
        link="/leads",
        branch_id=lead.branch_id,
        exclude_user_id=actor.id,
    )

    return Lead.objects.select_related("course", "branch").get(id=lead.id)


def update_lead(
    *,
    actor: CustomUser,
    lead_id: UUID,
    data: dict[str, object],
) -> Lead:
    lead = get_lead(actor=actor, lead_id=lead_id)
    if "full_name" in data:
        lead.full_name = str(data["full_name"])
    if "phone_number" in data:
        lead.phone_number = str(data["phone_number"])
    if "status" in data:
        lead.status = str(data["status"])
    if "source" in data:
        lead.source = str(data["source"])
    if "note" in data:
        lead.note = str(data["note"])
    if "course_id" in data:
        course_id = _parse_optional_uuid(data["course_id"], "course_id")
        if (
            course_id is not None
            and not Course.objects.filter(
                id=course_id,
                center_id=lead.center_id,
            ).exists()
        ):
            raise ValidationError({"course_id": "Kurs topilmadi."})
        lead.course_id = course_id
    if "branch_id" in data and data["branch_id"] is not None:
        requested_branch_id = _parse_optional_uuid(data["branch_id"], "branch_id")
        lead.branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=requested_branch_id,
        )
    lead.save()
    return Lead.objects.select_related("course", "branch").get(id=lead.id)


@transaction.atomic
def convert_lead_to_student(
    *,
    actor: CustomUser,
    lead_id: UUID,
    group_id: UUID | None = None,
    discount: Decimal = Decimal("0.00"),
    discount_note: str = "",
    start_date: date | None = None,
) -> Lead:
    lead = get_lead(actor=actor, lead_id=lead_id)
    if lead.converted_student_id is not None:
        raise ValidationError({"detail": "Bu lid allaqachon o'quvchiga aylantirilgan."})

    student = Student.objects.create(
        center_id=lead.center_id,
        branch_id=lead.branch_id,
        full_name=lead.full_name,
        phone_number=lead.phone_number,
    )

    group: Group | None = None
    if group_id is not None:
        group = Group.objects.filter(id=group_id, center_id=lead.center_id).first()
        if group is None:
            raise ValidationError({"group_id": "Guruh topilmadi."})
        Enrollment.objects.create(
            center_id=lead.center_id,
            student=student,
            group=group,
            status=EnrollmentStatus.ACTIVE,
            discount=discount,
            discount_note=discount_note,
            start_date=start_date or date.today(),
        )

    lead.converted_student = student
    lead.status = LeadStatus.ENROLLED
    lead.save(update_fields=["converted_student", "status"])

    notify_roles(
        center_id=lead.center_id,
        roles=(UserRole.DIRECTOR, UserRole.ADMIN),
        title="Lid o'quvchiga aylandi",
        message=(
            f"{student.full_name} → {group.title}"
            if group is not None
            else student.full_name
        ),
        notification_type=NotificationType.ENROLLMENT,
        link=f"/students/{student.id}",
        branch_id=lead.branch_id,
        exclude_user_id=actor.id,
    )

    if (
        group is not None
        and group.teacher_id is not None
        and group.teacher_id != actor.id
    ):
        notify_user(
            center_id=lead.center_id,
            user_id=group.teacher_id,
            title="Guruhga yangi o'quvchi qo'shildi",
            message=f"{student.full_name} → {group.title}",
            notification_type=NotificationType.ENROLLMENT,
            link=f"/groups/{group.id}",
        )

    return Lead.objects.select_related("course", "branch").get(id=lead.id)
