from uuid import UUID

from django.db.models import QuerySet
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.branches.helpers import resolve_effective_branch_id
from apps.users.models import CustomUser, UserRole
from apps.users.repositories import UserRepository

ALLOWED_STAFF_ROLES_BY_ACTOR: dict[UserRole, frozenset[UserRole]] = {
    UserRole.DIRECTOR: frozenset(
        {
            UserRole.ADMIN,
            UserRole.TEACHER,
            UserRole.ACCOUNTANT,
        }
    ),
    UserRole.ADMIN: frozenset(
        {
            UserRole.TEACHER,
            UserRole.ACCOUNTANT,
        }
    ),
}


class UserService:
    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    def list_center_staff(
        self,
        *,
        actor: CustomUser,
        branch_id: UUID | None = None,
    ) -> QuerySet[CustomUser]:
        if actor.center_id is None:
            raise PermissionDenied(
                "Markazga biriktirilmagan foydalanuvchi xodimlar ro'yxatini ko'ra "
                "olmaydi.",
            )
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=branch_id,
        )
        return self._repository.get_staff_by_center(
            center_id=actor.center_id,
            branch_id=effective_branch_id,
        )

    def create_staff_member(
        self,
        *,
        actor: CustomUser,
        full_name: str,
        phone_number: str,
        password: str,
        role: UserRole,
        branch_id: UUID | None = None,
    ) -> CustomUser:
        if actor.center_id is None:
            raise PermissionDenied(
                "Markazga biriktirilmagan foydalanuvchi xodim yarata olmaydi.",
            )
        if actor.role is None:
            raise PermissionDenied("Sizda bu roldagi xodimni yaratish huquqi yo'q.")

        actor_role = UserRole(actor.role)
        allowed_roles = ALLOWED_STAFF_ROLES_BY_ACTOR.get(actor_role, frozenset())
        if role not in allowed_roles:
            raise PermissionDenied("Sizda bu roldagi xodimni yaratish huquqi yo'q.")

        if self._repository.get_by_phone(phone_number) is not None:
            raise ValidationError(
                {
                    "phone_number": "Bu telefon raqami allaqachon ro'yxatdan o'tgan.",
                }
            )

        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=branch_id,
        )

        return self._repository.create_staff(
            center_id=actor.center_id,
            full_name=full_name,
            phone_number=phone_number,
            password=password,
            role=role,
            branch_id=effective_branch_id,
        )
