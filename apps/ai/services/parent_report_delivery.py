import html
from uuid import UUID

from apps.academics.models import Student
from apps.ai.repositories import AIUsageLogRepository
from apps.notifications.services.telegram_parent_service import TelegramParentService
from apps.users.models import Center


class ParentReportDeliveryError(Exception):
    """Telegramga hisobot yuborishda tashqi xatolik."""


class ParentReportDeliveryService:
    def __init__(
        self,
        repository: AIUsageLogRepository,
        telegram_service: TelegramParentService,
    ) -> None:
        self.repository = repository
        self.telegram_service = telegram_service

    def get_student(self, student_id: UUID, center: Center) -> Student:
        return self.repository.get_student_for_center(
            student_id=student_id,
            center=center,
        )

    def send_to_telegram(
        self,
        student: Student,
        center: Center,
        month_str: str,
        text: str,
    ) -> None:
        if not student.telegram_chat_id:
            raise ValueError("O'quvchining ota-onasi Telegramga ulanmagan.")

        formatted = (
            f"<b>Oylik hisobot ({html.escape(month_str)})</b>\n"
            f"<i>{html.escape(center.name)} — {html.escape(student.full_name)}</i>\n\n"
            f"{html.escape(text)}"
        )
        ok = self.telegram_service.send_message(
            chat_id=int(student.telegram_chat_id),
            text=formatted,
        )
        if not ok:
            raise ParentReportDeliveryError("Telegramga yuborishda xatolik yuz berdi.")
