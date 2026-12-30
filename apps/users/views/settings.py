from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.containers import get_user_settings_service
from apps.users.serializers.settings import (
    CenterSettingsSerializer,
    ChangePasswordSerializer,
    ProfileUpdateSerializer,
)
from apps.users.views.base import get_actor


class MeUpdateView(APIView):
    permission_classes = (IsAuthenticated,)

    def patch(self, request: Request) -> Response:
        actor = get_actor(request)
        serializer = ProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = get_user_settings_service().update_profile(
            actor=actor,
            full_name=serializer.validated_data["full_name"],
        )
        return Response(data, status=status.HTTP_200_OK)


class ChangePasswordView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request: Request) -> Response:
        actor = get_actor(request)
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        get_user_settings_service().change_password(
            actor=actor,
            old_password=serializer.validated_data["old_password"],
            new_password=serializer.validated_data["new_password"],
        )
        return Response(
            {"detail": "Parol muvaffaqiyatli o'zgartirildi."},
            status=status.HTTP_200_OK,
        )


class CenterSettingsView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        actor = get_actor(request)
        center = get_user_settings_service().get_center_for_view(actor=actor)
        return Response(
            CenterSettingsSerializer(center).data,
            status=status.HTTP_200_OK,
        )

    def patch(self, request: Request) -> Response:
        actor = get_actor(request)
        center = get_user_settings_service().get_center_for_update(actor=actor)
        serializer = CenterSettingsSerializer(
            center,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)
