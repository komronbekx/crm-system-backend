from uuid import UUID

from apps.academics.models import Course
from apps.branches.models import Branch
from apps.leads.models import Lead
from apps.users.models import Center


class LeadWebhookRepository:
    def get_active_center_by_key(self, api_key: str) -> Center | None:
        return Center.objects.filter(lead_api_key=api_key, is_active=True).first()

    def get_active_branch(
        self,
        *,
        center_id: UUID,
        branch_id: UUID | None = None,
    ) -> Branch | None:
        qs = Branch.objects.filter(center_id=center_id, is_active=True)
        if branch_id is not None:
            branch = qs.filter(id=branch_id).first()
            if branch is not None:
                return branch
        return qs.first()

    def get_course(self, *, course_id: UUID, center: Center) -> Course | None:
        return Course.objects.filter(id=course_id, center=center).first()

    def create_lead(
        self,
        *,
        center: Center,
        branch: Branch | None,
        course: Course | None,
        full_name: str,
        phone_number: str,
        status: str,
        source: str,
        note: str,
    ) -> Lead:
        return Lead.objects.create(
            center=center,
            branch=branch,
            course=course,
            full_name=full_name,
            phone_number=phone_number,
            status=status,
            source=source,
            note=note,
        )
