from uuid import UUID

from django.db.models import QuerySet

from apps.core.repositories import BaseRepository
from apps.users.models import CustomUser, UserRole


class UserRepository(BaseRepository):
    model = CustomUser

    def get_by_phone(self, phone_number: str) -> CustomUser | None:
        return CustomUser.objects.filter(phone_number=phone_number).first()

    def get_staff_by_center(self, center_id: UUID) -> QuerySet[CustomUser]:
        return (
            CustomUser.objects.filter(center_id=center_id)
            .select_related("center")
            .order_by("-created_at")
        )

    def create_staff(
            self,
            *,
            center_id: UUID,
            full_name: str,
            phone_number: str,
            password: str,
            role: UserRole,
    ) -> CustomUser:
        return CustomUser.objects.create_user(
            phone_number=phone_number,
            password=password,
            full_name=full_name,
            role=role,
            center_id=center_id,
        )

    def get_by_id_in_center(self, *, user_id: UUID, center_id: UUID) -> CustomUser | None:
        return CustomUser.objects.filter(id=user_id, center_id=center_id).first()
