from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.users.models import CustomUser, UserRole


class IsAttendanceEditorOrAccountantReadOnly(BasePermission):
    def has_permission(self, request: Request, view: APIView) -> bool:
        user = request.user
        if not isinstance(user, CustomUser) or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return user.role in (
                UserRole.DIRECTOR,
                UserRole.ADMIN,
                UserRole.TEACHER,
                UserRole.ACCOUNTANT,
            )
        return user.role in (UserRole.DIRECTOR, UserRole.ADMIN, UserRole.TEACHER)
