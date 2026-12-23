from uuid import UUID

from django.db.models import QuerySet

from apps.core.repositories import BaseRepository
from apps.users.models import CustomUser, UserRole


class UserRepository(BaseRepository):
    model = CustomUser

    def get_by_phone(self, phone_number: str) -> CustomUser | None:
        return (
            CustomUser.objects.select_related("branch")
            .filter(
                phone_number=phone_number,
            )
            .first()
        )

    def get_staff_by_center(
        self,
        center_id: UUID,
        branch_id: UUID | None = None,
    ) -> QuerySet[CustomUser]:
        qs = (
            CustomUser.objects.filter(center_id=center_id)
            .select_related("center", "branch")
            .order_by("-created_at")
        )
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        return qs

    def create_staff(
        self,
        *,
        center_id: UUID,
        full_name: str,
        phone_number: str,
        password: str,
        role: UserRole,
        branch_id: UUID | None = None,
    ) -> CustomUser:
        user = CustomUser.objects.create_user(
            phone_number=phone_number,
            password=password,
            full_name=full_name,
            role=role,
            center_id=center_id,
            branch_id=branch_id,
        )
        return CustomUser.objects.select_related("center", "branch").get(id=user.id)

    def get_by_id_in_center(
        self,
        *,
        user_id: UUID,
        center_id: UUID,
    ) -> CustomUser | None:
        return (
            CustomUser.objects.select_related("branch")
            .filter(id=user_id, center_id=center_id)
            .first()
        )
