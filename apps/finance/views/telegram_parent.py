import hmac
import html
import logging
from typing import Any
from uuid import UUID

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import Student
from apps.notifications.services.telegram_parent_service import TelegramParentService
from apps.users.models import CustomUser, UserRole
from config.env import env

logger = logging.getLogger(__name__)


class TelegramParentWebhookView(APIView):
    """Telegram botdan keladigan `/start <token>` webhookini qabul qiladi."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request: Request) -> Response:
        expected_secret = env.TELEGRAM_WEBHOOK_SECRET.strip()
        if expected_secret:
            provided = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
            if not hmac.compare_digest(provided, expected_secret):
                return Response(
                    {"detail": "Invalid secret token."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        data: Any = request.data
        if not isinstance(data, dict):
            return Response({"ok": True})

        message = data.get("message")
        if not isinstance(message, dict):
            return Response({"ok": True})

        chat = message.get("chat")
        text = message.get("text")
        if not isinstance(chat, dict) or not isinstance(text, str):
            return Response({"ok": True})

        chat_id = chat.get("id")
        if not isinstance(chat_id, int):
            return Response({"ok": True})

        service = TelegramParentService()
        parts = text.strip().split(maxsplit=1)
        if not parts or parts[0].split("@")[0] != "/start":
            return Response({"ok": True})

        if len(parts) < 2 or not parts[1].strip():
            service.send_message(
                chat_id=chat_id,
                text=(
                    "Assalomu alaykum! Botni ulash uchun o'quv markazdan olingan "
                    "maxsus havola orqali kiring."
                ),
            )
            return Response({"ok": True})

        token = parts[1].strip()
        student = (
            Student.objects.select_related("center")
            .filter(telegram_link_token=token)
            .first()
        )
        if student is None:
            service.send_message(
                chat_id=chat_id,
                text="Havola eskirgan yoki noto'g'ri. Iltimos, markaz adminidan yangi havola so'rang.",
            )
            return Response({"ok": True})

        student.telegram_chat_id = chat_id
        student.save(update_fields=["telegram_chat_id"])
        service.send_message(
            chat_id=chat_id,
            text=(
                f"Muvaffaqiyatli ulandi!\n\n"
                f"<b>O'quvchi:</b> {html.escape(student.full_name)}\n"
                f"<b>Markaz:</b> {html.escape(student.center.name)}\n\n"
                f"Endi bu chatga darsga kelmaganlik, elektron to'lov cheklari "
                f"va to'lov eslatmalari avtomatik keladi."
            ),
        )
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

        student = Student.objects.filter(
            id=student_id,
            center_id=user.center_id,
        ).first()
        if student is None:
            return Response(
                {"detail": "O'quvchi topilmadi."},
                status=status.HTTP_404_NOT_FOUND,
            )

        token = student.ensure_telegram_link_token()
        service = TelegramParentService()
        return Response(
            {
                "connected": student.telegram_chat_id is not None,
                "connect_url": service.build_connect_link(token),
                "bot_username": env.TELEGRAM_PARENT_BOT_USERNAME.strip().lstrip("@"),
            }
        )
