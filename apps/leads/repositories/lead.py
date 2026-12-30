from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db.models import Q, QuerySet

from apps.academics.models import Course, Enrollment, EnrollmentStatus, Group, Student
from apps.core.repositories import BaseRepository
from apps.leads.models import Lead


class LeadRepository(BaseRepository):
    model = Lead

    def list_by_center(
        self,
        *,
        center_id: UUID,
        branch_id: UUID | None = None,
        status: str | None = None,
        search: str | None = None,
    ) -> QuerySet[Lead]:
        qs = (
            Lead.objects.filter(center_id=center_id)
            .select_related("course", "branch")
            .order_by("-created_at")
        )
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        if status:
            qs = qs.filter(status=status)
        if search:
            qs = qs.filter(
                Q(full_name__icontains=search) | Q(phone_number__icontains=search)
            )
        return qs

    def get_by_id_in_center(
        self,
        *,
        lead_id: UUID,
        center_id: UUID,
        branch_id: UUID | None = None,
    ) -> Lead | None:
        qs = Lead.objects.filter(id=lead_id, center_id=center_id).select_related(
            "course", "branch"
        )
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        return qs.first()

    def course_exists(self, *, course_id: UUID, center_id: UUID) -> bool:
        return Course.objects.filter(id=course_id, center_id=center_id).exists()

    def get_group_in_center(self, *, group_id: UUID, center_id: UUID) -> Group | None:
        return Group.objects.filter(id=group_id, center_id=center_id).first()

    def create_lead(
        self,
        *,
        center_id: UUID,
        branch_id: UUID | None,
        full_name: str,
        phone_number: str,
        status: str,
        source: str,
        course_id: UUID | None,
        note: str,
    ) -> Lead:
        lead = Lead.objects.create(
            center_id=center_id,
            branch_id=branch_id,
            full_name=full_name,
            phone_number=phone_number,
            status=status,
            source=source,
            course_id=course_id,
            note=note,
        )
        return Lead.objects.select_related("course", "branch").get(id=lead.id)

    def reload_with_relations(self, lead_id: UUID) -> Lead:
        return Lead.objects.select_related("course", "branch").get(id=lead_id)

    def create_student_from_lead(self, lead: Lead) -> Student:
        return Student.objects.create(
            center_id=lead.center_id,
            branch_id=lead.branch_id,
            full_name=lead.full_name,
            phone_number=lead.phone_number,
        )

    def create_enrollment(
        self,
        *,
        center_id: UUID,
        student: Student,
        group: Group,
        discount: Decimal,
        discount_note: str,
        start_date: date,
    ) -> Enrollment:
        return Enrollment.objects.create(
            center_id=center_id,
            student=student,
            group=group,
            status=EnrollmentStatus.ACTIVE,
            discount=discount,
            discount_note=discount_note,
            start_date=start_date,
        )
