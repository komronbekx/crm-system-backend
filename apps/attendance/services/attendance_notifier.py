from uuid import UUID

from django.db import transaction

from apps.attendance.models import Lesson
from apps.attendance.repositories import AttendanceRepository
from apps.notifications.models import NotificationType
from apps.notifications.services import notify_user
from apps.notifications.tasks import send_absence_telegram_task


class AttendanceNotifierService:
    def __init__(self, attendance_repository: AttendanceRepository) -> None:
        self._attendance_repository = attendance_repository

    def notify_absences(
        self,
        *,
        lesson: Lesson,
        newly_absent_ids: list[UUID],
    ) -> None:
        if not newly_absent_ids:
            return
        user_ids = self._attendance_repository.get_notifiable_user_ids(
            center_id=lesson.center_id,
            student_ids=newly_absent_ids,
        )
        for user_id in user_ids:
            notify_user(
                center_id=lesson.center_id,
                user_id=user_id,
                title="Darsga kelmaganingiz qayd etildi",
                message=f"{lesson.group.title} — {lesson.lesson_date}",
                notification_type=NotificationType.SYSTEM,
                link="/my-profile",
            )

        lesson_id_str = str(lesson.id)
        absent_id_strs = [str(student_id) for student_id in newly_absent_ids]
        transaction.on_commit(
            lambda: send_absence_telegram_task.delay(lesson_id_str, absent_id_strs)
        )
