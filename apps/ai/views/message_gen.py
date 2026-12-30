from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from apps.ai.containers import (
    get_ai_usage_limit_service,
    get_outreach_message_service,
)
from apps.ai.models import AIRequestType
from apps.ai.serializers import (
    AiGenerateMessageRequestSerializer,
    AiGenerateMessageResponseSerializer,
)
from apps.ai.views.base import ALLOWED_MESSAGE_ROLES, BaseAiView


class AiGenerateMessageView(BaseAiView):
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
        actor = self.get_actor(request)
        self.require_roles(actor, ALLOWED_MESSAGE_ROLES)
        center = self.require_center(actor)

        serializer = AiGenerateMessageRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        limits = get_ai_usage_limit_service()
        limits.ensure_limit(center)
        message = get_outreach_message_service().generate(
            message_type=data["message_type"],
            recipient_name=data["recipient_name"],
            context_text=data.get("context_text", ""),
            tone=data["tone"],
            lang=data.get("lang", "uz"),
        )
        limits.record_usage(
            center=center,
            user=actor,
            request_type=AIRequestType.GENERATE_MESSAGE,
        )
        return Response({"message": message}, status=status.HTTP_200_OK)
