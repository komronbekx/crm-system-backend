from rest_framework.exceptions import PermissionDenied
from rest_framework.request import Request

from apps.users.models import CustomUser


def get_actor(request: Request) -> CustomUser:
    if not isinstance(request.user, CustomUser):
        raise PermissionDenied("Autentifikatsiya talab qilinadi.")
    return request.user
