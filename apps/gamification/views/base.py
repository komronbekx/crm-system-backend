from uuid import UUID

from rest_framework.exceptions import NotAuthenticated, ValidationError
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.users.models import Center, CustomUser


class BaseGamificationView(APIView):
    def get_actor(self, request: Request) -> CustomUser:
        if not isinstance(request.user, CustomUser):
            raise NotAuthenticated("Avtorizatsiya talab qilinadi.")
        return request.user

    def require_center(self, actor: CustomUser) -> Center:
        center = getattr(actor, "center", None)
        if not isinstance(center, Center):
            raise ValidationError("O'quv markaz topilmadi.")
        return center

    @staticmethod
    def parse_uuid(raw: str | None) -> UUID | None:
        if not raw:
            return None
        try:
            return UUID(raw)
        except ValueError:
            return None
