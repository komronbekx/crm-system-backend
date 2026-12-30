from uuid import UUID

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.containers import get_telegram_parent_link_service
from apps.users.models import CustomUser, UserRole


class TelegramParentWebhookView(APIView):
    """Telegram botdan keladigan `/start <token>` webhookini qabul qiladi."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request: Request) -> Response:
        service = get_telegram_parent_link_service()
        provided = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not service.verify_webhook_secret(provided):
            return Response(
                {"detail": "Invalid secret token."},
                status=status.HTTP_403_FORBIDDEN,
            )
        service.handle_webhook(request.data)
        return Response({"ok": True})


class StudentTelegramLinkView(APIView):
    """Admin/direktor uchun o'quvchini Telegramga ulash havolasini qaytaradi."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request, student_id: UUID) -> Response:
        user = request.user
        if not isinstance(user, CustomUser) or user.role not in (
            UserRole.DIRECTOR,
            UserRole.ADMIN,
        ):
            return Response(
                {"detail": "Ruxsat yo'q."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if user.center_id is None:
            return Response(
                {"detail": "Markaz topilmadi."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        payload = get_telegram_parent_link_service().get_link_payload(
            student_id=student_id,
            center_id=user.center_id,
        )
        return Response(payload)
