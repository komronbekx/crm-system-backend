import html
import re

from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.notifications.telegram import send_telegram_message

from .container import get_health_service
from .management.commands.seed_demo import create_demo_workspace
from .schemas import get_health_schema


class HealthResponseView(APIView):
    permission_classes = [AllowAny]

    @get_health_schema
    def get(self, request: Request) -> Response:
        service = get_health_service()
        data, status_code = service.get_system_health()
        return Response(data, status=status_code)


class DemoRequestSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    center_name = serializers.CharField(max_length=150)
    phone_number = serializers.CharField(max_length=20)
    plan = serializers.CharField(max_length=50)

    def validate_phone_number(self, value: str) -> str:
        if not re.fullmatch(r"\+998\d{9}", value):
            raise serializers.ValidationError(
                "Telefon raqami +998XXXXXXXXX formatida bo'lishi kerak.",
            )
        return value


class DemoRequestView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "demo_request"

    def post(self, request: Request) -> Response:
        serializer = DemoRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        text = (
            "<b>🚀 Yangi EduCRM so'rovi!</b>\n\n"
            f"<b>Ism:</b> {html.escape(data['name'])}\n"
            f"<b>Markaz:</b> {html.escape(data['center_name'])}\n"
            f"<b>Telefon:</b> {html.escape(data['phone_number'])}\n"
            f"<b>Tarif:</b> {html.escape(data['plan'])}"
        )
        send_telegram_message(text)
        return Response({"ok": True}, status=status.HTTP_201_CREATED)


class DemoLoginView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "demo_login"

    def post(self, request: Request) -> Response:
        director = create_demo_workspace()
        refresh = RefreshToken.for_user(director)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_200_OK,
        )
