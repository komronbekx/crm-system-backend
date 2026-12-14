from uuid import UUID

from django.db.models import QuerySet

from apps.academics.models import Enrollment
from apps.finance.repositories import DebtorRepository
from apps.finance.services.common import require_center_id
from apps.users.models import CustomUser


class DebtorService:
    def __init__(self, repository: DebtorRepository) -> None:
        self._repository = repository

    def list_debtors(
        self,
        *,
        actor: CustomUser,
        group_id: UUID | None = None,
        search: str | None = None,
    ) -> QuerySet[Enrollment]:
        center_id = require_center_id(actor)
        return self._repository.list_debtors_by_center(
            center_id=center_id,
            group_id=group_id,
            search=search,
        )
