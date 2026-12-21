from datetime import date
from uuid import UUID

from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.branches.helpers import resolve_effective_branch_id
from apps.reports.repositories import (
    DashboardReportData,
    GroupReportRow,
    ReportRepository,
)
from apps.users.models import CustomUser


def _require_center_id(actor: CustomUser) -> UUID:
    if actor.center_id is None:
        raise PermissionDenied(
            "Markazga biriktirilmagan foydalanuvchi hisobotlarni ko'ra olmaydi."
        )
    return actor.center_id


class ReportService:
    def __init__(self, repository: ReportRepository) -> None:
        self._repository = repository

    def get_dashboard(
        self,
        *,
        actor: CustomUser,
        start_date: date | None = None,
        end_date: date | None = None,
        branch_id: UUID | None = None,
    ) -> DashboardReportData:
        center_id = _require_center_id(actor)
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=branch_id,
        )
        if start_date is not None and end_date is not None and end_date < start_date:
            raise ValidationError(
                {
                    "end_date": "Tugash sanasi boshlanish sanasidan oldin bo'lishi mumkin emas."
                }
            )
        return self._repository.get_dashboard_data(
            center_id=center_id,
            start_date=start_date,
            end_date=end_date,
            branch_id=effective_branch_id,
        )

    def get_groups_report(
        self,
        *,
        actor: CustomUser,
        branch_id: UUID | None = None,
    ) -> list[GroupReportRow]:
        center_id = _require_center_id(actor)
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=branch_id,
        )
        return self._repository.get_groups_report(
            center_id=center_id,
            branch_id=effective_branch_id,
        )
