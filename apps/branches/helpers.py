from uuid import UUID

from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.branches.models import Branch
from apps.users.models import CustomUser, UserRole


def resolve_effective_branch_id(
    *,
    actor: CustomUser,
    requested_branch_id: UUID | None = None,
) -> UUID | None:
    """Foydalanuvchi roli va so'rovga qarab amaldagi branch_id ni qaytaradi."""
    center_id = getattr(actor, "center_id", None)
    if center_id is None:
        raise PermissionDenied("Foydalanuvchi hech qanday markazga biriktirilmagan.")

    actor_branch_id = getattr(actor, "branch_id", None)
    if actor.role != UserRole.DIRECTOR and actor_branch_id is not None:
        if requested_branch_id is not None and requested_branch_id != actor_branch_id:
            raise PermissionDenied(
                "Siz faqat o'z filialingiz ma'lumotlarini ko'ra olasiz."
            )
        return UUID(str(actor_branch_id))

    if requested_branch_id is not None:
        exists = Branch.objects.filter(
            id=requested_branch_id,
            center_id=center_id,
        ).exists()
        if not exists:
            raise ValidationError({"branch_id": "Filial ushbu markazda topilmadi."})
        return requested_branch_id

    return None
