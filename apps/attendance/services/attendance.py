from uuid import UUID

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.academics.models import Student
from apps.academics.repositories import EnrollmentRepository
from apps.attendance.models import Attendance, AttendanceStatus, Lesson
from apps.attendance.repositories import AttendanceRepository, LessonRepository
from apps.attendance.services.common import require_center_id
from apps.gamification.models import PointReason, PointTransaction
from apps.notifications.models import NotificationType
from apps.notifications.services import notify_user
from apps.notifications.tasks import send_absence_telegram_task
from apps.users.models import CustomUser, UserRole


class AttendanceService:
    def __init__(
        self,
        attendance_repository: AttendanceRepository,
        lesson_repository: LessonRepository,
        enrollment_repository: EnrollmentRepository,
    ) -> None:
        self._attendance_repository = attendance_repository
        self._lesson_repository = lesson_repository
        self._enrollment_repository = enrollment_repository

    def _get_accessible_lesson(self, *, actor: CustomUser, lesson_id: UUID) -> Lesson:
        center_id = require_center_id(actor)
        teacher_id = actor.id if actor.role == UserRole.TEACHER else None
        lesson = self._lesson_repository.get_by_id_in_center(
            lesson_id=lesson_id,
            center_id=center_id,
            teacher_id=teacher_id,
        )
        if lesson is None:
            raise NotFound("Dars topilmadi.")
        return lesson

    def list_lesson_attendance(
        self,
        *,
        actor: CustomUser,
        lesson_id: UUID,
    ) -> QuerySet[Attendance]:
        lesson = self._get_accessible_lesson(actor=actor, lesson_id=lesson_id)
        return self._attendance_repository.list_by_lesson(
            lesson_id=lesson.id,
            center_id=lesson.center_id,
        )

    def mark_attendance(
        self,
        *,
        actor: CustomUser,
        lesson_id: UUID,
        items: list[tuple[UUID, AttendanceStatus]],
    ) -> list[Attendance]:
        if not items:
            raise ValidationError({"items": "Kamida bitta o'quvchi yuborilishi kerak."})

        lesson = self._get_accessible_lesson(actor=actor, lesson_id=lesson_id)

        if (
            actor.role == UserRole.TEACHER
            and lesson.lesson_date != timezone.localdate()
        ):
            raise PermissionDenied(
                "O'qituvchi faqat bugungi dars davomatini belgilashi yoki o'zgartirishi mumkin."
            )

        seen_ids: set[UUID] = set()
        for student_id, _ in items:
            if student_id in seen_ids:
                raise ValidationError(
                    {"items": "So'rovda bir xil o'quvchi takrorlanmasligi kerak."}
                )
            seen_ids.add(student_id)

        active_student_ids = (
            self._enrollment_repository.get_active_student_ids_in_group(
                group_id=lesson.group_id,
                center_id=lesson.center_id,
            )
        )
        invalid_ids = seen_ids - active_student_ids
        if invalid_ids:
            raise ValidationError(
                {
                    "items": "Faqat ushbu guruhda faol bo'lgan o'quvchilarga davomat belgilanadi."
                }
            )

        absent_student_ids = [
            student_id
            for student_id, status in items
            if status == AttendanceStatus.ABSENT_UNEXCUSED
        ]
        previously_absent_ids: set[UUID] = set()
        if absent_student_ids:
            previously_absent_ids = set(
                Attendance.objects.filter(
                    lesson_id=lesson.id,
                    center_id=lesson.center_id,
                    student_id__in=absent_student_ids,
                    status=AttendanceStatus.ABSENT_UNEXCUSED,
                ).values_list("student_id", flat=True)
            )
        newly_absent_ids = [
            student_id
            for student_id in absent_student_ids
            if student_id not in previously_absent_ids
        ]

        records = self._attendance_repository.upsert_bulk(
            center_id=lesson.center_id,
            lesson_id=lesson.id,
            items=items,
        )

        present_student_ids = [
            student_id
            for student_id, status in items
            if status == AttendanceStatus.PRESENT
        ]
        not_present_student_ids = [
            student_id
            for student_id, status in items
            if status != AttendanceStatus.PRESENT
        ]

        if present_student_ids:
            existing_point_student_ids = set(
                PointTransaction.objects.filter(
                    center_id=lesson.center_id,
                    lesson_id=lesson.id,
                    reason=PointReason.ATTENDANCE,
                    student_id__in=present_student_ids,
                ).values_list("student_id", flat=True)
            )
            new_point_rows = [
                PointTransaction(
                    center_id=lesson.center_id,
                    student_id=student_id,
                    group_id=lesson.group_id,
                    lesson_id=lesson.id,
                    points=5,
                    reason=PointReason.ATTENDANCE,
                    note=f"Darsga keldi ({lesson.lesson_date})",
                    awarded_by_id=actor.id,
                )
                for student_id in present_student_ids
                if student_id not in existing_point_student_ids
            ]
            if new_point_rows:
                PointTransaction.objects.bulk_create(new_point_rows)

        if not_present_student_ids:
            PointTransaction.objects.filter(
                center_id=lesson.center_id,
                lesson_id=lesson.id,
                reason=PointReason.ATTENDANCE,
                student_id__in=not_present_student_ids,
            ).delete()

        if newly_absent_ids:
            students = Student.objects.filter(
                id__in=newly_absent_ids,
                center_id=lesson.center_id,
                user_id__isnull=False,
            ).only("id", "user_id")
            for student in students:
                if student.user_id is not None:
                    notify_user(
                        center_id=lesson.center_id,
                        user_id=student.user_id,
                        title="Darsga kelmaganingiz qayd etildi",
                        message=f"{lesson.group.title} — {lesson.lesson_date}",
                        notification_type=NotificationType.SYSTEM,
                        link="/my-profile",
                    )

            lesson_id_str = str(lesson.id)
            absent_id_strs = [str(student_id) for student_id in newly_absent_ids]
            transaction.on_commit(
                lambda: send_absence_telegram_task.delay(
                    lesson_id_str,
                    absent_id_strs,
                )
            )

        return records
