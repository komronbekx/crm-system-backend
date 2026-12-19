from uuid import UUID

from django.db.models import QuerySet
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.branches.models import Branch
from apps.branches.repositories import BranchRepository
from apps.users.models import CustomUser


def require_center_id(actor: CustomUser) -> UUID:
    center_id = getattr(actor, "center_id", None)
    if center_id is None:
        raise PermissionDenied("Foydalanuvchi hech qanday markazga biriktirilmagan.")
    return UUID(str(center_id))


class BranchService:
    def __init__(self, branch_repository: BranchRepository) -> None:
        self._branch_repository = branch_repository

    def list_branches(
        self,
        *,
        actor: CustomUser,
        is_active: bool | None = None,
    ) -> QuerySet[Branch]:
        center_id = require_center_id(actor)
        return self._branch_repository.list_by_center(
            center_id=center_id,
            is_active=is_active,
        )

    def get_branch(self, *, actor: CustomUser, branch_id: UUID) -> Branch:
        center_id = require_center_id(actor)
        branch = self._branch_repository.get_by_id_in_center(
            branch_id=branch_id,
            center_id=center_id,
        )
        if branch is None:
            raise NotFound("Filial topilmadi.")
        return branch

    def create_branch(
        self,
        *,
        actor: CustomUser,
        name: str,
        address: str = "",
        phone_number: str = "",
    ) -> Branch:
        center_id = require_center_id(actor)
        clean_name = name.strip()
        if not clean_name:
            raise ValidationError({"name": "Filial nomi bo'sh bo'lmasligi kerak."})

        if self._branch_repository.exists_by_name_in_center(
            center_id=center_id,
            name=clean_name,
        ):
            raise ValidationError(
                {"name": "Ushbu markazda bunday nomli filial allaqachon mavjud."}
            )

        return self._branch_repository.create(
            center_id=center_id,
            name=clean_name,
            address=address.strip(),
            phone_number=phone_number.strip(),
        )

    def update_branch(
        self,
        *,
        actor: CustomUser,
        branch_id: UUID,
        name: str | None = None,
        address: str | None = None,
        phone_number: str | None = None,
        is_active: bool | None = None,
    ) -> Branch:
        branch = self.get_branch(actor=actor, branch_id=branch_id)
        clean_name: str | None = None

        if name is not None:
            clean_name = name.strip()
            if not clean_name:
                raise ValidationError({"name": "Filial nomi bo'sh bo'lmasligi kerak."})
            if self._branch_repository.exists_by_name_in_center(
                center_id=branch.center_id,
                name=clean_name,
                exclude_id=branch.id,
            ):
                raise ValidationError(
                    {"name": "Ushbu markazda bunday nomli filial allaqachon mavjud."}
                )

        return self._branch_repository.update(
            branch=branch,
            name=clean_name,
            address=address.strip() if address is not None else None,
            phone_number=phone_number.strip() if phone_number is not None else None,
            is_active=is_active,
        )
