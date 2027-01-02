import hmac
import html
import logging
from typing import Any
from uuid import UUID

from rest_framework.exceptions import NotFound

from apps.notifications.repositories.telegram_parent import TelegramParentRepository
from apps.notifications.services.telegram_parent_service import TelegramParentService
from config.env import env

logger = logging.getLogger(__name__)


class TelegramParentLinkService:
    def __init__(
        self,
        repository: TelegramParentRepository,
        telegram_service: TelegramParentService,
    ) -> None:
        self._repository = repository
        self._telegram_service = telegram_service

    def verify_webhook_secret(self, provided: str) -> bool:
        expected = env.TELEGRAM_WEBHOOK_SECRET.strip()
        if not expected:
            logger.error("TELEGRAM_WEBHOOK_SECRET sozlanmagan")
            return False
        if not provided:
            return False
        return hmac.compare_digest(provided, expected)

    def get_link_payload(self, *, student_id: UUID, center_id: UUID) -> dict[str, Any]:
        student = self._repository.get_by_id_in_center(
            student_id=student_id,
            center_id=center_id,
        )
        if student is None:
            raise NotFound("O'quvchi topilmadi.")
        token = student.ensure_telegram_link_token()
        return {
            "student_id": str(student.id),
            "connected": student.telegram_chat_id is not None,
            "connect_link": self._telegram_service.build_connect_link(token),
        }

    def handle_webhook(self, data: object) -> None:
        if not isinstance(data, dict):
            return
        message = data.get("message")
        if not isinstance(message, dict):
            return
        chat = message.get("chat")
        if not isinstance(chat, dict) or "id" not in chat:
            return
        text = str(message.get("text", "")).strip()
        if not text.startswith("/start"):
            return

        parts = text.split(maxsplit=1)
        chat_id = int(chat["id"])
        if len(parts) < 2 or not parts[1].strip():
            self._telegram_service.send_message(
                chat_id=chat_id,
                text="Ulash uchun o'quv markazidan berilgan havola orqali kiring.",
            )
            return

        token = parts[1].strip()
        student = self._repository.get_by_link_token(token)
        if student is None:
            self._telegram_service.send_message(
                chat_id=chat_id,
                text="Havola noto'g'ri yoki eskirgan.",
            )
            return

        self._repository.save_chat_id(student, chat_id)
        self._telegram_service.send_message(
            chat_id=chat_id,
            text=(
                f"Muvaffaqiyatli ulandi!\n\n"
                f"<b>O'quvchi:</b> {html.escape(student.full_name)}\n"
                f"<b>Markaz:</b> {html.escape(student.center.name)}"
            ),
        )
