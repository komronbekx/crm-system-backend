from uuid import UUID

from apps.academics.models import Student


class TelegramParentRepository:
    def get_student_by_token(self, token: str) -> Student | None:
        return (
            Student.objects.select_related("center")
            .filter(telegram_link_token=token)
            .first()
        )

    def link_chat_id(self, *, student: Student, chat_id: int) -> None:
        student.telegram_chat_id = chat_id
        student.save(update_fields=["telegram_chat_id"])

    def get_student_in_center(
        self,
        *,
        student_id: UUID,
        center_id: UUID,
    ) -> Student | None:
        return Student.objects.filter(
            id=student_id,
            center_id=center_id,
        ).first()
