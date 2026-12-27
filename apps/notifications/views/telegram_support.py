import contextlib
import hmac
import logging
from typing import Any

from django.conf import settings
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.models import SupportTicket
from apps.notifications.services.telegram_support_service import (
    TelegramAPIError,
    TelegramSupportService,
)

logger = logging.getLogger(__name__)

WELCOME_TEXT = (
    "Assalomu alaykum! 👋\n"
    "Bu <b>Edulo</b> qo'llab-quvvatlash boti.\n\n"
    "Savol, taklif yoki murojaatingizni shu yerga yozing — "
    "tez orada sizga shu yerda javob beramiz."
)

SERVICE_KEYS = {
    "forum_topic_created",
    "forum_topic_edited",
    "forum_topic_closed",
    "forum_topic_reopened",
    "general_forum_topic_hidden",
    "general_forum_topic_unhidden",
}


def _extract_user_info(message: dict[str, Any]) -> tuple[str, str]:
    from_user = message.get("from")
    if not isinstance(from_user, dict):
        return "", ""
    first = str(from_user.get("first_name", "")).strip()
    last = str(from_user.get("last_name", "")).strip()
    full_name = f"{first} {last}".strip()
    username = str(from_user.get("username", "")).strip()
    return full_name, username


class TelegramSupportWebhookView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request: Request) -> Response:
        secret = str(getattr(settings, "TELEGRAM_SUPPORT_WEBHOOK_SECRET", ""))
        incoming = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if secret and not hmac.compare_digest(incoming, secret):
            return Response({"ok": False}, status=403)

        group_id: int | None = getattr(settings, "TELEGRAM_SUPPORT_GROUP_ID", None)
        if not group_id:
            logger.error("TELEGRAM_SUPPORT_GROUP_ID sozlanmagan")
            return Response({"ok": True})

        data = request.data
        if not isinstance(data, dict):
            return Response({"ok": True})

        message = data.get("message")
        if not isinstance(message, dict):
            return Response({"ok": True})

        # Botning o'z xabarlari va topic xizmat xabarlarini o'tkazib yuboramiz
        from_user = message.get("from")
        if isinstance(from_user, dict) and from_user.get("is_bot"):
            return Response({"ok": True})
        if any(key in message for key in SERVICE_KEYS):
            return Response({"ok": True})

        chat = message.get("chat")
        if (
            not isinstance(chat, dict)
            or "id" not in chat
            or "message_id" not in message
        ):
            return Response({"ok": True})

        chat_id = int(chat["id"])
        chat_type = str(chat.get("type", ""))
        message_id = int(message["message_id"])

        if chat_type == "private":
            self._handle_user_message(
                group_id=group_id,
                user_chat_id=chat_id,
                message_id=message_id,
                message=message,
            )
        elif chat_id == group_id:
            self._handle_admin_reply(message=message, message_id=message_id)

        return Response({"ok": True})

    def _create_topic_and_header(
        self,
        *,
        group_id: int,
        user_chat_id: int,
        full_name: str,
        username: str,
    ) -> int:
        topic_name = full_name or (f"@{username}" if username else f"ID {user_chat_id}")
        topic_id = TelegramSupportService.create_forum_topic(
            group_id=group_id,
            name=topic_name,
        )
        header = TelegramSupportService.format_user_header(
            full_name=full_name,
            username=username,
            user_chat_id=user_chat_id,
        )
        TelegramSupportService.send_message(
            chat_id=group_id,
            message_thread_id=topic_id,
            text=header,
        )
        return topic_id

    def _handle_user_message(
        self,
        *,
        group_id: int,
        user_chat_id: int,
        message_id: int,
        message: dict[str, Any],
    ) -> None:
        text = str(message.get("text", "")).strip()
        if text.startswith("/start"):
            with contextlib.suppress(TelegramAPIError):
                TelegramSupportService.send_message(
                    chat_id=user_chat_id,
                    text=WELCOME_TEXT,
                )
            return

        full_name, username = _extract_user_info(message)
        ticket = SupportTicket.objects.filter(user_chat_id=user_chat_id).first()

        try:
            if ticket is None:
                topic_id = self._create_topic_and_header(
                    group_id=group_id,
                    user_chat_id=user_chat_id,
                    full_name=full_name,
                    username=username,
                )
                ticket = SupportTicket.objects.create(
                    user_chat_id=user_chat_id,
                    topic_id=topic_id,
                    full_name=full_name,
                    username=username,
                )
            elif ticket.full_name != full_name or ticket.username != username:
                ticket.full_name = full_name
                ticket.username = username
                ticket.save(update_fields=["full_name", "username", "updated_at"])

            TelegramSupportService.copy_message(
                chat_id=group_id,
                from_chat_id=user_chat_id,
                message_id=message_id,
                message_thread_id=ticket.topic_id,
            )
        except TelegramAPIError as exc:
            # Agar admin mavzuni o'chirib yuborgan bo'lsa — yangisini ochib qayta yuboramiz
            if ticket is not None and "thread not found" in exc.description.lower():
                new_topic_id = self._create_topic_and_header(
                    group_id=group_id,
                    user_chat_id=user_chat_id,
                    full_name=full_name,
                    username=username,
                )
                ticket.topic_id = new_topic_id
                ticket.save(update_fields=["topic_id", "updated_at"])
                TelegramSupportService.copy_message(
                    chat_id=group_id,
                    from_chat_id=user_chat_id,
                    message_id=message_id,
                    message_thread_id=new_topic_id,
                )
            else:
                logger.warning("User xabarini topicga yuborishda xato: %s", exc)

    def _handle_admin_reply(
        self,
        *,
        message: dict[str, Any],
        message_id: int,
    ) -> None:
        thread_id = message.get("message_thread_id")
        if thread_id is None:
            return

        ticket = SupportTicket.objects.filter(topic_id=int(thread_id)).first()
        if ticket is None:
            return

        from_chat_id = int(message["chat"]["id"])
        try:
            TelegramSupportService.copy_message(
                chat_id=ticket.user_chat_id,
                from_chat_id=from_chat_id,
                message_id=message_id,
            )
        except TelegramAPIError as exc:
            logger.warning("Admin javobini yuborishda xato: %s", exc)
            with contextlib.suppress(TelegramAPIError):
                TelegramSupportService.send_message(
                    chat_id=from_chat_id,
                    message_thread_id=int(thread_id),
                    text="⚠️ Xabar yetkazilmadi (foydalanuvchi botni bloklagan bo'lishi mumkin).",
                )
