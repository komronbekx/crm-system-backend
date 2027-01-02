import hmac
import logging

from django.conf import settings
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.containers import get_telegram_support_handler_service

logger = logging.getLogger(__name__)

SERVICE_KEYS = {
    "forum_topic_created",
    "forum_topic_edited",
    "forum_topic_closed",
    "forum_topic_reopened",
    "general_forum_topic_hidden",
    "general_forum_topic_unhidden",
}


class TelegramSupportWebhookView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request: Request) -> Response:
        secret = str(getattr(settings, "TELEGRAM_SUPPORT_WEBHOOK_SECRET", "")).strip()
        if not secret:
            logger.error("TELEGRAM_SUPPORT_WEBHOOK_SECRET sozlanmagan")
            return Response({"ok": False}, status=403)

        incoming = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not incoming or not hmac.compare_digest(incoming, secret):
            return Response({"ok": False}, status=403)

        group_id: int | None = getattr(settings, "TELEGRAM_SUPPORT_GROUP_ID", None)
        if not group_id:
            logger.error("TELEGRAM_SUPPORT_GROUP_ID sozlanmagan")
            return Response({"ok": True})

        data = request.data
        message = data.get("message") if isinstance(data, dict) else None
        if not isinstance(message, dict):
            return Response({"ok": True})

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

        service = get_telegram_support_handler_service()
        chat_id = int(chat["id"])
        message_id = int(message["message_id"])

        if str(chat.get("type", "")) == "private":
            service.handle_user_message(
                group_id=group_id,
                user_chat_id=chat_id,
                message_id=message_id,
                message=message,
            )
        elif chat_id == group_id:
            service.handle_admin_reply(message=message, message_id=message_id)

        return Response({"ok": True})
