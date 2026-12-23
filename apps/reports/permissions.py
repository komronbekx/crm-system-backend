from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.users.models import CustomUser, UserRole


class IsReportViewer(BasePermission):
    def has_permission(self, request: Request, view: APIView) -> bool:
        user = request.user
        if not isinstance(user, CustomUser) or not user.is_authenticated:
            return False
        return user.role in (UserRole.DIRECTOR, UserRole.ADMIN, UserRole.ACCOUNTANT)
