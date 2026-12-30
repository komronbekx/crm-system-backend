from typing import Any

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.leads.containers import get_lead_webhook_service
from apps.leads.serializers.webhook import PublicLeadCreateSerializer
from apps.users.models import CustomUser, UserRole


class PublicLeadCreateView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()

    @extend_schema(
        tags=["Leads"],
        summary="Tashqi manbadan (Telegram, sayt, reklama) lid qabul qilish",
        request=PublicLeadCreateSerializer,
        responses={201: dict[str, Any]},
    )
    def post(self, request: Request) -> Response:
        api_key = request.headers.get("X-API-Key", "").strip()
        serializer = PublicLeadCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        lead = get_lead_webhook_service().create_from_webhook(
            api_key=api_key,
            data=serializer.validated_data,
        )
        return Response(
            {"ok": True, "id": str(lead.id)},
            status=status.HTTP_201_CREATED,
        )


class RegenerateLeadApiKeyView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        tags=["Settings"],
        summary="Markazning lid webhook API kalitini yangilash (faqat Direktor)",
        responses={200: dict[str, str]},
    )
    def post(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, CustomUser) or user.role != UserRole.DIRECTOR:
            raise PermissionDenied("Faqat Direktor API kalitni yangilashi mumkin.")
        if user.center is None:
            raise PermissionDenied("Foydalanuvchi o'quv markazga biriktirilmagan.")

        new_key = get_lead_webhook_service().regenerate_api_key(user.center)
        return Response({"lead_api_key": new_key}, status=status.HTTP_200_OK)
