from rest_framework import status
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.users.schemas import login_schema, me_schema, refresh_schema
from apps.users.serializers import UserReadSerializer
from apps.users.views.base import get_actor


class LoginView(TokenObtainPairView):
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "login"

    def get_permissions(self) -> list[BasePermission]:
        return [AllowAny()]

    @login_schema
    def post(self, request: Request, *args: object, **kwargs: object) -> Response:
        return super().post(request, *args, **kwargs)


class RefreshView(TokenRefreshView):
    @refresh_schema
    def post(self, request: Request, *args: object, **kwargs: object) -> Response:
        return super().post(request, *args, **kwargs)


class MeView(APIView):
    permission_classes = (IsAuthenticated,)

    @me_schema
    def get(self, request: Request) -> Response:
        actor = get_actor(request)
        serializer = UserReadSerializer(actor)
        return Response(serializer.data, status=status.HTTP_200_OK)
