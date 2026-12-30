from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from apps.ai.containers import (
    get_ai_usage_limit_service,
    get_parent_report_delivery_service,
    get_parent_report_service,
)
from apps.ai.models import AIRequestType
from apps.ai.serializers import (
    AiParentReportPreviewRequestSerializer,
    AiParentReportPreviewResponseSerializer,
)
from apps.ai.views.base import ALLOWED_REPORT_ROLES, BaseAiView


class AiParentReportPreviewView(BaseAiView):
    permission_classes = (IsAuthenticated,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "ai"

    @extend_schema(
        tags=["AI"],
        summary="Ota-onalar uchun oylik AI hisobot matnini yaratish",
        request=AiParentReportPreviewRequestSerializer,
        responses={200: AiParentReportPreviewResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        actor = self.get_actor(request)
        self.require_roles(actor, ALLOWED_REPORT_ROLES)
        center = self.require_center(actor)

        serializer = AiParentReportPreviewRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        delivery = get_parent_report_delivery_service()
        student = delivery.get_student(data["student_id"], center)

        limits = get_ai_usage_limit_service()
        limits.ensure_limit(center)
        try:
            text = get_parent_report_service().generate(
                student=student,
                month_str=data["month"],
                lang=data["lang"],
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception:
            return Response(
                {"detail": "AI xizmatiga ulanishda xatolik yuz berdi."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        limits.record_usage(
            center=center,
            user=actor,
            request_type=AIRequestType.GENERATE_MESSAGE,
        )
        return Response(
            {"text": text, "telegram_connected": bool(student.telegram_chat_id)},
            status=status.HTTP_200_OK,
        )
