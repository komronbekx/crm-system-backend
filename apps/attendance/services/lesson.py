from datetime import date, time
from uuid import UUID

from django.db.models import QuerySet
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.academics.repositories import GroupRepository
from apps.attendance.models import Lesson
from apps.attendance.repositories import LessonRepository
from apps.attendance.services.common import require_center_id
from apps.branches.helpers import resolve_effective_branch_id
from apps.users.models import CustomUser, UserRole


class LessonService:
    def __init__(
        self,
        lesson_repository: LessonRepository,
        group_repository: GroupRepository,
    ) -> None:
        self._lesson_repository = lesson_repository
        self._group_repository = group_repository

    def list_lessons(
        self,
        *,
        actor: CustomUser,
        group_id: UUID | None = None,
        lesson_date: date | None = None,
        branch_id: UUID | None = None,
    ) -> QuerySet[Lesson]:
        center_id = require_center_id(actor)
        teacher_id = actor.id if actor.role == UserRole.TEACHER else None
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=branch_id,
        )
        return self._lesson_repository.list_by_center(
            center_id=center_id,
            teacher_id=teacher_id,
            group_id=group_id,
            lesson_date=lesson_date,
            branch_id=effective_branch_id,
        )

    def create_lesson(
        self,
        *,
        actor: CustomUser,
        group_id: UUID,
        lesson_date: date,
        start_time: time,
        end_time: time,
    ) -> Lesson:
        center_id = require_center_id(actor)

        if end_time <= start_time:
            raise ValidationError(
                {"end_time": "Tugash vaqti boshlanish vaqtidan keyin bo'lishi kerak."}
            )

        group = self._group_repository.get_by_id_in_center(
            group_id=group_id,
            center_id=center_id,
        )
        if group is None:
            raise ValidationError({"group_id": "Guruh ushbu markazda topilmadi."})

        if actor.role == UserRole.TEACHER and group.teacher_id != actor.id:
            raise PermissionDenied(
                "Siz faqat o'z guruhlaringiz uchun dars yarata olasiz."
            )

        return self._lesson_repository.create_lesson(
            center_id=center_id,
            group_id=group_id,
            lesson_date=lesson_date,
            start_time=start_time,
            end_time=end_time,
        )
