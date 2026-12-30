from uuid import UUID

from django.db.models import QuerySet
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.academics.repositories import EnrollmentRepository
from apps.attendance.models import Attendance, AttendanceStatus, Lesson
from apps.attendance.repositories import (
    AttendancePointsRepository,
    AttendanceRepository,
    LessonRepository,
)
from apps.attendance.services.attendance_notifier import AttendanceNotifierService
from apps.attendance.services.common import require_center_id
from apps.users.models import CustomUser, UserRole


class AttendanceService:
    def __init__(
        self,
        attendance_repository: AttendanceRepository,
        lesson_repository: LessonRepository,
        enrollment_repository: EnrollmentRepository,
        points_repository: AttendancePointsRepository,
        notifier_service: AttendanceNotifierService,
    ) -> None:
        self._attendance_repository = attendance_repository
        self._lesson_repository = lesson_repository
        self._enrollment_repository = enrollment_repository
        self._points_repository = points_repository
        self._notifier_service = notifier_service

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

    def _validate_items(
        self,
        *,
        lesson: Lesson,
        items: list[tuple[UUID, AttendanceStatus]],
    ) -> None:
        if not items:
            raise ValidationError({"items": "Kamida bitta o'quvchi yuborilishi kerak."})
        seen: set[UUID] = set()
        for student_id, _ in items:
            if student_id in seen:
                raise ValidationError(
                    {"items": "So'rovda bir xil o'quvchi takrorlanmasligi kerak."}
                )
            seen.add(student_id)
        active_ids = self._enrollment_repository.get_active_student_ids_in_group(
            group_id=lesson.group_id,
            center_id=lesson.center_id,
        )
        if seen - active_ids:
            raise ValidationError(
                {
                    "items": "Faqat ushbu guruhda faol bo'lgan o'quvchilarga davomat belgilanadi."
                }
            )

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
        lesson = self._get_accessible_lesson(actor=actor, lesson_id=lesson_id)
        if (
            actor.role == UserRole.TEACHER
            and lesson.lesson_date != timezone.localdate()
        ):
            raise PermissionDenied(
                "O'qituvchi faqat bugungi dars davomatini belgilashi yoki o'zgartirishi mumkin."
            )
        self._validate_items(lesson=lesson, items=items)

        absent_ids = [
            sid for sid, st in items if st == AttendanceStatus.ABSENT_UNEXCUSED
        ]
        prev_absent = (
            self._attendance_repository.get_absent_student_ids(
                lesson_id=lesson.id,
                center_id=lesson.center_id,
                student_ids=absent_ids,
            )
            if absent_ids
            else set()
        )
        newly_absent_ids = [sid for sid in absent_ids if sid not in prev_absent]

        records = self._attendance_repository.upsert_bulk(
            center_id=lesson.center_id,
            lesson_id=lesson.id,
            items=items,
        )

        present_ids = [sid for sid, st in items if st == AttendanceStatus.PRESENT]
        not_present_ids = [sid for sid, st in items if st != AttendanceStatus.PRESENT]
        self._points_repository.award_present_points(
            center_id=lesson.center_id,
            group_id=lesson.group_id,
            lesson_id=lesson.id,
            lesson_date=lesson.lesson_date,
            student_ids=present_ids,
            awarded_by_id=actor.id,
        )
        self._points_repository.revoke_absent_points(
            center_id=lesson.center_id,
            lesson_id=lesson.id,
            student_ids=not_present_ids,
        )
        self._notifier_service.notify_absences(
            lesson=lesson,
            newly_absent_ids=newly_absent_ids,
        )
        return records
