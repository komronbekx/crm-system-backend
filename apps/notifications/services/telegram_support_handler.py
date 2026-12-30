import contextlib
import logging
from typing import Any

from apps.notifications.repositories.support_ticket import SupportTicketRepository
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


class TelegramSupportHandlerService:
    def __init__(self, ticket_repo: SupportTicketRepository) -> None:
        self._ticket_repo = ticket_repo

    @staticmethod
    def extract_user_info(message: dict[str, Any]) -> tuple[str, str]:
        from_user = message.get("from")
        if not isinstance(from_user, dict):
            return "", ""
        first = str(from_user.get("first_name", "")).strip()
        last = str(from_user.get("last_name", "")).strip()
        return f"{first} {last}".strip(), str(from_user.get("username", "")).strip()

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

    def handle_user_message(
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

        full_name, username = self.extract_user_info(message)
        ticket = self._ticket_repo.get_by_user_chat_id(user_chat_id)
        try:
            if ticket is None:
                topic_id = self._create_topic_and_header(
                    group_id=group_id,
                    user_chat_id=user_chat_id,
                    full_name=full_name,
                    username=username,
                )
                ticket = self._ticket_repo.create(
                    user_chat_id=user_chat_id,
                    topic_id=topic_id,
                    full_name=full_name,
                    username=username,
                )
            elif ticket.full_name != full_name or ticket.username != username:
                ticket = self._ticket_repo.update_profile(
                    ticket,
                    full_name=full_name,
                    username=username,
                )

            TelegramSupportService.copy_message(
                chat_id=group_id,
                from_chat_id=user_chat_id,
                message_id=message_id,
                message_thread_id=ticket.topic_id,
            )
        except TelegramAPIError as exc:
            if ticket is not None and "thread not found" in exc.description.lower():
                new_topic_id = self._create_topic_and_header(
                    group_id=group_id,
                    user_chat_id=user_chat_id,
                    full_name=full_name,
                    username=username,
                )
                self._ticket_repo.update_topic_id(ticket, new_topic_id)
                TelegramSupportService.copy_message(
                    chat_id=group_id,
                    from_chat_id=user_chat_id,
                    message_id=message_id,
                    message_thread_id=new_topic_id,
                )
            else:
                logger.warning("User xabarini topicga yuborishda xato: %s", exc)

    def handle_admin_reply(
        self,
        *,
        message: dict[str, Any],
        message_id: int,
    ) -> None:
        thread_id = message.get("message_thread_id")
        if thread_id is None:
            return
        ticket = self._ticket_repo.get_by_topic_id(int(thread_id))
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
