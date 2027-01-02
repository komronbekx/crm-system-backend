from uuid import UUID

from rest_framework.exceptions import PermissionDenied

from apps.branches.helpers import resolve_effective_branch_id
from apps.users.models import CustomUser


def require_center_id(actor: CustomUser) -> UUID:
    if actor.center_id is None:
        raise PermissionDenied(
            "Markazga biriktirilmagan foydalanuvchi bu amalni bajara olmaydi."
        )
    return actor.center_id


def ensure_branch_access(actor: CustomUser, branch_id: UUID | None) -> None:
    """Filialga bog'langan xodim boshqa filial yozuvini o'zgartira olmaydi."""
    actor_branch_id = resolve_effective_branch_id(actor=actor)
    if actor_branch_id is not None and branch_id != actor_branch_id:
        raise PermissionDenied("Bu yozuv sizning filialingizga tegishli emas.")
