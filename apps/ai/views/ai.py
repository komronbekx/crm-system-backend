from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.ai.limits import ensure_ai_limit, record_ai_usage
from apps.ai.models import AIRequestType
from apps.ai.serializers import (
    AiChatRequestSerializer,
    AiChatResponseSerializer,
    AiDashboardInsightsRequestSerializer,
    AiDashboardInsightsResponseSerializer,
    AiGenerateMessageRequestSerializer,
    AiGenerateMessageResponseSerializer,
)
from apps.ai.services import (
    answer_assistant_chat,
    generate_dashboard_insights,
    generate_outreach_message,
)
from apps.reports.permissions import IsReportViewer
from apps.users.models import Center, CustomUser, UserRole


def _get_actor(request: Request) -> CustomUser:
    if not isinstance(request.user, CustomUser):
        raise PermissionDenied("Autentifikatsiya talab qilinadi.")
    return request.user


def _require_center(actor: CustomUser) -> Center:
    if actor.center is None:
        raise PermissionDenied("Foydalanuvchi o'quv markazga biriktirilmagan.")
    return actor.center


class AiChatView(APIView):
    permission_classes = (IsAuthenticated,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "ai"

    @extend_schema(
        tags=["AI"],
        summary="EduAI umumiy yordamchi (rolga mos kontekst bilan)",
        request=AiChatRequestSerializer,
        responses={200: AiChatResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
        center = _require_center(actor)
        serializer = AiChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        ensure_ai_limit(center)
        reply = answer_assistant_chat(
            actor=actor,
            message=data["message"],
            branch_id=data.get("branch_id"),
            history=data.get("history", []),
            lang=data.get("lang", "uz"),
        )
        record_ai_usage(center=center, user=actor, request_type=AIRequestType.CHAT)
        return Response({"reply": reply}, status=status.HTTP_200_OK)


class AiDashboardInsightsView(APIView):
    permission_classes = (IsReportViewer,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "ai"

    @extend_schema(
        tags=["AI"],
        summary="Dashboard ma'lumotlari bo'yicha AI tahlil va tavsiyalar",
        request=AiDashboardInsightsRequestSerializer,
        responses={200: AiDashboardInsightsResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
        center = _require_center(actor)
        serializer = AiDashboardInsightsRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        ensure_ai_limit(center)
        summary = generate_dashboard_insights(
            actor=actor,
            branch_id=serializer.validated_data.get("branch_id"),
            lang=serializer.validated_data.get("lang", "uz"),
        )
        record_ai_usage(
            center=center,
            user=actor,
            request_type=AIRequestType.DASHBOARD_INSIGHTS,
        )
        return Response({"summary": summary}, status=status.HTTP_200_OK)


class AiGenerateMessageView(APIView):
    permission_classes = (IsAuthenticated,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "ai"

    @extend_schema(
        tags=["AI"],
        summary="Lid yoki qarzdor uchun tayyor xabar matni yaratish",
        request=AiGenerateMessageRequestSerializer,
        responses={200: AiGenerateMessageResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
        if actor.role not in (UserRole.DIRECTOR, UserRole.ADMIN, UserRole.ACCOUNTANT):
            raise PermissionDenied("Bu amalga ruxsatingiz yo'q.")
        center = _require_center(actor)

        serializer = AiGenerateMessageRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        ensure_ai_limit(center)
        message = generate_outreach_message(
            message_type=data["message_type"],
            recipient_name=data["recipient_name"],
            context_text=data.get("context_text", ""),
            tone=data["tone"],
            lang=data.get("lang", "uz"),
        )
        record_ai_usage(
            center=center,
            user=actor,
            request_type=AIRequestType.GENERATE_MESSAGE,
        )
        return Response({"message": message}, status=status.HTTP_200_OK)
