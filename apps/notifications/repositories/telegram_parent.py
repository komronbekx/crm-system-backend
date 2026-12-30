from uuid import UUID

from apps.academics.models import Student


class TelegramParentRepository:
    def get_by_id_in_center(
        self, *, student_id: UUID, center_id: UUID
    ) -> Student | None:
        return (
            Student.objects.select_related("center")
            .filter(id=student_id, center_id=center_id)
            .first()
        )

    def get_by_link_token(self, token: str) -> Student | None:
        return (
            Student.objects.select_related("center")
            .filter(telegram_link_token=token)
            .first()
        )

    def save_chat_id(self, student: Student, chat_id: int) -> Student:
        student.telegram_chat_id = chat_id
        student.save(update_fields=["telegram_chat_id"])
        return student
