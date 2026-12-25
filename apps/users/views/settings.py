from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.models import UserRole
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

        actor.full_name = serializer.validated_data["full_name"].strip()
        actor.save(update_fields=["full_name"])

        return Response(
            {
                "id": str(actor.id),
                "full_name": actor.full_name,
                "phone_number": actor.phone_number,
                "role": (actor.role or "").lower(),
            },
            status=status.HTTP_200_OK,
        )


class ChangePasswordView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request: Request) -> Response:
        actor = get_actor(request)
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        old_password = serializer.validated_data["old_password"]
        new_password = serializer.validated_data["new_password"]

        if not actor.check_password(old_password):
            raise ValidationError({"old_password": "Joriy parol noto'g'ri."})

        actor.set_password(new_password)
        actor.save(update_fields=["password"])
        return Response(
            {"detail": "Parol muvaffaqiyatli o'zgartirildi."},
            status=status.HTTP_200_OK,
        )


class CenterSettingsView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        actor = get_actor(request)
        if actor.role not in (UserRole.DIRECTOR, UserRole.ADMIN):
            raise PermissionDenied(
                "Faqat Direktor va Admin markaz sozlamalarini ko'ra oladi.",
            )
        if actor.center is None:
            raise ValidationError({"detail": "O'quv markaz biriktirilmagan."})
        return Response(
            CenterSettingsSerializer(actor.center).data,
            status=status.HTTP_200_OK,
        )

    def patch(self, request: Request) -> Response:
        actor = get_actor(request)
        if actor.role != UserRole.DIRECTOR:
            raise PermissionDenied(
                "Faqat Direktor markaz sozlamalarini o'zgartira oladi.",
            )
        if actor.center is None:
            raise ValidationError({"detail": "O'quv markaz biriktirilmagan."})

        serializer = CenterSettingsSerializer(
            actor.center,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)
