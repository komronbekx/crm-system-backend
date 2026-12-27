import html
import json
import logging
import urllib.error
import urllib.request
from typing import Any

from django.conf import settings

logger = logging.getLogger(__name__)


class TelegramAPIError(Exception):
    def __init__(self, description: str, status_code: int = 400) -> None:
        super().__init__(description)
        self.description = description
        self.status_code = status_code


class TelegramSupportService:
    BASE_URL = "https://api.telegram.org/bot{token}/{method}"

    @classmethod
    def _token(cls) -> str:
        return str(getattr(settings, "TELEGRAM_SUPPORT_BOT_TOKEN", ""))

    @classmethod
    def _call(cls, method: str, payload: dict[str, Any]) -> dict[str, Any]:
        token = cls._token()
        if not token:
            raise TelegramAPIError("TELEGRAM_SUPPORT_BOT_TOKEN sozlanmagan", 500)

        url = cls.BASE_URL.format(token=token, method=method)
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                parsed: dict[str, Any] = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            try:
                err_data = json.loads(body)
                desc = str(err_data.get("description", body))
            except json.JSONDecodeError:
                desc = body or str(exc)
            logger.warning("Telegram support API xato (%s): %s", method, desc)
            raise TelegramAPIError(desc, exc.code) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            logger.warning("Telegram support tarmoq xatosi (%s): %s", method, exc)
            raise TelegramAPIError(str(exc), 502) from exc

        if not parsed.get("ok"):
            raise TelegramAPIError(str(parsed.get("description", "Unknown error")))
        return parsed

    @classmethod
    def create_forum_topic(cls, *, group_id: int, name: str) -> int:
        clean_name = name.strip()[:128] or "Yangi murojaat"
        resp = cls._call(
            "createForumTopic",
            {"chat_id": group_id, "name": clean_name},
        )
        result = resp.get("result")
        if not isinstance(result, dict) or "message_thread_id" not in result:
            raise TelegramAPIError("message_thread_id qaytmadi")
        return int(result["message_thread_id"])

    @classmethod
    def send_message(
        cls,
        *,
        chat_id: int,
        text: str,
        message_thread_id: int | None = None,
    ) -> None:
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
        }
        if message_thread_id is not None:
            payload["message_thread_id"] = message_thread_id
        cls._call("sendMessage", payload)

    @classmethod
    def copy_message(
        cls,
        *,
        chat_id: int,
        from_chat_id: int,
        message_id: int,
        message_thread_id: int | None = None,
    ) -> None:
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "from_chat_id": from_chat_id,
            "message_id": message_id,
        }
        if message_thread_id is not None:
            payload["message_thread_id"] = message_thread_id
        cls._call("copyMessage", payload)

    @classmethod
    def format_user_header(
        cls,
        *,
        full_name: str,
        username: str,
        user_chat_id: int,
    ) -> str:
        safe_name = html.escape(full_name or "Noma'lum")
        user_line = (
            f"@{html.escape(username)}" if username else "<i>username yo'q</i>"
        )
        return (
            f"🆕 <b>Yangi murojaat</b>\n"
            f"👤 {safe_name} ({user_line})\n"
            f"🆔 <code>{user_chat_id}</code>"
        )
