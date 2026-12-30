from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.users.models import Center, CustomUser, UserRole


class UserSettingsService:
    def update_profile(self, *, actor: CustomUser, full_name: str) -> dict[str, str]:
        actor.full_name = full_name.strip()
        actor.save(update_fields=["full_name"])
        return {
            "id": str(actor.id),
            "full_name": actor.full_name,
            "phone_number": actor.phone_number,
            "role": (actor.role or "").lower(),
        }

    def change_password(
        self,
        *,
        actor: CustomUser,
        old_password: str,
        new_password: str,
    ) -> None:
        if not actor.check_password(old_password):
            raise ValidationError({"old_password": "Joriy parol noto'g'ri."})
        actor.set_password(new_password)
        actor.save(update_fields=["password"])

    def get_center_for_view(self, *, actor: CustomUser) -> Center:
        if actor.role not in (UserRole.DIRECTOR, UserRole.ADMIN):
            raise PermissionDenied(
                "Faqat Direktor va Admin markaz sozlamalarini ko'ra oladi.",
            )
        if actor.center is None:
            raise ValidationError({"detail": "O'quv markaz biriktirilmagan."})
        return actor.center

    def get_center_for_update(self, *, actor: CustomUser) -> Center:
        if actor.role != UserRole.DIRECTOR:
            raise PermissionDenied(
                "Faqat Direktor markaz sozlamalarini o'zgartira oladi.",
            )
        if actor.center is None:
            raise ValidationError({"detail": "O'quv markaz biriktirilmagan."})
        return actor.center
