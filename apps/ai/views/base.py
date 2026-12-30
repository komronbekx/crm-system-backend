from rest_framework.exceptions import PermissionDenied
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.users.models import Center, CustomUser, UserRole

ALLOWED_REPORT_ROLES = (
    UserRole.DIRECTOR,
    UserRole.ADMIN,
    UserRole.ACCOUNTANT,
    UserRole.TEACHER,
)
ALLOWED_MESSAGE_ROLES = (
    UserRole.DIRECTOR,
    UserRole.ADMIN,
    UserRole.ACCOUNTANT,
)


class BaseAiView(APIView):
    def get_actor(self, request: Request) -> CustomUser:
        if not isinstance(request.user, CustomUser):
            raise PermissionDenied("Autentifikatsiya talab qilinadi.")
        return request.user

    def require_center(self, actor: CustomUser) -> Center:
        if actor.center is None:
            raise PermissionDenied("Foydalanuvchi o'quv markazga biriktirilmagan.")
        return actor.center

    def require_roles(self, actor: CustomUser, roles: tuple[str, ...]) -> None:
        if actor.role not in roles:
            raise PermissionDenied("Bu amalga ruxsatingiz yo'q.")
