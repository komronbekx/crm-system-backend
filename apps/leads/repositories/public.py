from uuid import UUID

from django.db.models import QuerySet
from django.shortcuts import get_object_or_404

from apps.academics.models import Course
from apps.branches.models import Branch
from apps.leads.models import Lead, LeadSource, LeadStatus
from apps.users.models import Center


class PublicLeadRepository:
    def get_active_center(self, api_key: str) -> Center:
        return get_object_or_404(Center, lead_api_key=api_key, is_active=True)

    def list_courses(self, center: Center) -> QuerySet[Course]:
        return Course.objects.filter(center=center).order_by("title")

    def list_branches(self, center_id: UUID) -> QuerySet[Branch]:
        return Branch.objects.filter(center_id=center_id).order_by("name")

    def get_course(self, *, course_id: UUID, center: Center) -> Course | None:
        return Course.objects.filter(id=course_id, center=center).first()

    def get_branch(self, *, branch_id: UUID, center_id: UUID) -> Branch | None:
        return Branch.objects.filter(id=branch_id, center_id=center_id).first()

    def create_public_lead(
        self,
        *,
        center: Center,
        branch: Branch | None,
        course: Course | None,
        full_name: str,
        phone_number: str,
        note: str,
    ) -> Lead:
        return Lead.objects.create(
            center=center,
            branch=branch,
            course=course,
            full_name=full_name,
            phone_number=phone_number,
            status=LeadStatus.NEW,
            source=LeadSource.WEBSITE,
            note=note,
        )
