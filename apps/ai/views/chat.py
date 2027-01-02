from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from apps.ai.containers import (
    get_ai_usage_limit_service,
    get_assistant_chat_service,
)
from apps.ai.models import AIRequestType
from apps.ai.serializers import AiChatRequestSerializer, AiChatResponseSerializer
from apps.ai.views.base import BaseAiView


class AiChatView(BaseAiView):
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
        actor = self.get_actor(request)
        center = self.require_center(actor)
        serializer = AiChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        limits = get_ai_usage_limit_service()
        limits.check_and_record_usage(
            center=center,
            user=actor,
            request_type=AIRequestType.CHAT,
        )
        reply = get_assistant_chat_service().answer(
            actor=actor,
            message=data["message"],
            branch_id=data.get("branch_id"),
            history=data.get("history", []),
            lang=data.get("lang", "uz"),
        )
        return Response({"reply": reply}, status=status.HTTP_200_OK)
