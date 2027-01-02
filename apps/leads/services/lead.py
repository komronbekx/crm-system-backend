from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from apps.academics.models import Group
from apps.academics.services.common import require_center_id
from apps.branches.helpers import resolve_effective_branch_id
from apps.leads.models import Lead, LeadStatus
from apps.leads.repositories import LeadRepository
from apps.notifications.models import NotificationType
from apps.notifications.services import notify_roles, notify_user
from apps.users.models import CustomUser, UserRole


class LeadService:
    def __init__(self, repository: LeadRepository) -> None:
        self._repository = repository

    @staticmethod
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
        self,
        *,
        actor: CustomUser,
        branch_id: UUID | None = None,
        status: str | None = None,
        search: str | None = None,
    ) -> QuerySet[Lead]:
        center_id = require_center_id(actor)
        effective_branch_id = resolve_effective_branch_id(
            actor=actor, requested_branch_id=branch_id
        )
        return self._repository.list_by_center(
            center_id=center_id,
            branch_id=effective_branch_id,
            status=status,
            search=search,
        )

    def get_lead(self, *, actor: CustomUser, lead_id: UUID) -> Lead:
        center_id = require_center_id(actor)
        effective_branch_id = resolve_effective_branch_id(
            actor=actor, requested_branch_id=None
        )
        lead = self._repository.get_by_id_in_center(
            lead_id=lead_id,
            center_id=center_id,
            branch_id=effective_branch_id,
        )
        if lead is None:
            raise NotFound("Lid topilmadi.")
        return lead

    def create_lead(self, *, actor: CustomUser, data: dict[str, object]) -> Lead:
        center_id = require_center_id(actor)
        requested_branch_id = self._parse_optional_uuid(
            data.get("branch_id"), "branch_id"
        )
        effective_branch_id = resolve_effective_branch_id(
            actor=actor, requested_branch_id=requested_branch_id
        )
        course_id = self._parse_optional_uuid(data.get("course_id"), "course_id")
        if course_id is not None and not self._repository.course_exists(
            course_id=course_id, center_id=center_id
        ):
            raise ValidationError({"course_id": "Kurs topilmadi."})

        lead = self._repository.create_lead(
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
        return lead

    def update_lead(
        self,
        *,
        actor: CustomUser,
        lead_id: UUID,
        data: dict[str, object],
    ) -> Lead:
        lead = self.get_lead(actor=actor, lead_id=lead_id)
        for field in ("full_name", "phone_number", "status", "source", "note"):
            if field in data:
                setattr(lead, field, str(data[field]))
        if "course_id" in data:
            course_id = self._parse_optional_uuid(data["course_id"], "course_id")
            if course_id is not None and not self._repository.course_exists(
                course_id=course_id, center_id=lead.center_id
            ):
                raise ValidationError({"course_id": "Kurs topilmadi."})
            lead.course_id = course_id
        if "branch_id" in data and data["branch_id"] is not None:
            requested_branch_id = self._parse_optional_uuid(
                data["branch_id"], "branch_id"
            )
            lead.branch_id = resolve_effective_branch_id(
                actor=actor, requested_branch_id=requested_branch_id
            )
        lead.save()
        return self._repository.reload_with_relations(lead.id)

    @transaction.atomic
    def convert_to_student(
        self,
        *,
        actor: CustomUser,
        lead_id: UUID,
        group_id: UUID | None = None,
        discount: Decimal = Decimal("0.00"),
        discount_note: str = "",
        start_date: date | None = None,
    ) -> Lead:
        center_id = require_center_id(actor)
        effective_branch_id = resolve_effective_branch_id(
            actor=actor, requested_branch_id=None
        )
        lock_qs = Lead.objects.select_for_update().filter(
            id=lead_id,
            center_id=center_id,
        )
        if effective_branch_id is not None:
            lock_qs = lock_qs.filter(branch_id=effective_branch_id)
        lead = lock_qs.first()
        if lead is None:
            raise NotFound("Lid topilmadi.")

        if lead.converted_student_id is not None:
            raise ValidationError(
                {"detail": "Bu lid allaqachon o'quvchiga aylantirilgan."}
            )

        if discount < Decimal("0.00"):
            raise ValidationError({"discount": "Chegirma manfiy bo'lishi mumkin emas."})

        group: Group | None = None
        if group_id is not None:
            group = self._repository.get_group_in_center(
                group_id=group_id, center_id=lead.center_id
            )
            if group is None:
                raise ValidationError({"group_id": "Guruh topilmadi."})
            if (
                effective_branch_id is not None
                and group.branch_id != effective_branch_id
            ):
                raise ValidationError(
                    {"group_id": "Guruh sizning filialingizga tegishli emas."}
                )
            if lead.branch_id is not None and group.branch_id != lead.branch_id:
                raise ValidationError(
                    {"group_id": "Guruh lidning filialiga tegishli emas."}
                )
            if discount > group.course.price:
                raise ValidationError(
                    {"discount": "Chegirma kurs narxidan oshmasligi kerak."}
                )

        student = self._repository.create_student_from_lead(lead)
        if group is not None:
            self._repository.create_enrollment(
                center_id=lead.center_id,
                student=student,
                group=group,
                discount=discount,
                discount_note=discount_note,
                start_date=start_date or timezone.localdate(),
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
        return self._repository.reload_with_relations(lead.id)
