from apps.notifications.repositories import (
    NotificationRepository,
    SupportTicketRepository,
    TelegramParentRepository,
)
from apps.notifications.services.notification import NotificationService
from apps.notifications.services.telegram_parent_link import TelegramParentLinkService
from apps.notifications.services.telegram_parent_service import TelegramParentService
from apps.notifications.services.telegram_support_handler import (
    TelegramSupportHandlerService,
)


def get_notification_service() -> NotificationService:
    return NotificationService(repository=NotificationRepository())


def get_telegram_parent_link_service() -> TelegramParentLinkService:
    return TelegramParentLinkService(
        repository=TelegramParentRepository(),
        telegram_service=TelegramParentService(),
    )


def get_telegram_support_handler_service() -> TelegramSupportHandlerService:
    return TelegramSupportHandlerService(ticket_repo=SupportTicketRepository())
