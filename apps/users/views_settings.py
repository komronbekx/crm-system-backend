from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.models import Center, CustomUser, UserRole


class ProfileUpdateSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)


class CenterSettingsSerializer(serializers.ModelSerializer[Center]):
    class Meta:
        model = Center
        fields = ("id", "name", "phone_number", "address")
        read_only_fields = ("id",)


def _get_actor(request: Request) -> CustomUser:
    if not isinstance(request.user, CustomUser):
        raise PermissionDenied("Autentifikatsiya talab qilinadi.")
    return request.user


class MeUpdateView(APIView):
    permission_classes = (IsAuthenticated,)

    def patch(self, request: Request) -> Response:
        actor = _get_actor(request)
        serializer = ProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        actor.full_name = serializer.validated_data["full_name"].strip()
        actor.save(update_fields=["full_name"])

        return Response(
            {
                "id": str(actor.id),
                "full_name": actor.full_name,
                "phone_number": actor.phone_number,
                "role": actor.role.lower(),
            },
            status=status.HTTP_200_OK,
        )


class ChangePasswordView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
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
        actor = _get_actor(request)
        if actor.center is None:
            raise ValidationError({"detail": "O'quv markaz biriktirilmagan."})
        return Response(
            CenterSettingsSerializer(actor.center).data,
            status=status.HTTP_200_OK,
        )

    def patch(self, request: Request) -> Response:
        actor = _get_actor(request)
        if actor.role != UserRole.DIRECTOR:
            raise PermissionDenied("Faqat Direktor markaz sozlamalarini o'zgartira oladi.")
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
