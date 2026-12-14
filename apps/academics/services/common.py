from uuid import UUID

from rest_framework.exceptions import PermissionDenied

from apps.users.models import CustomUser


def require_center_id(actor: CustomUser) -> UUID:
    if actor.center_id is None:
        raise PermissionDenied(
            "Markazga biriktirilmagan foydalanuvchi bu amalni bajara olmaydi."
        )
    return actor.center_id
