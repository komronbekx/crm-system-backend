from datetime import date, time
from uuid import UUID

from django.db import transaction
from django.db.models import QuerySet

from apps.attendance.models import Lesson
from apps.core.repositories import BaseRepository


class LessonRepository(BaseRepository):
    model = Lesson

    def list_by_center(
        self,
        *,
        center_id: UUID,
        teacher_id: UUID | None = None,
        group_id: UUID | None = None,
        lesson_date: date | None = None,
        branch_id: UUID | None = None,
    ) -> QuerySet[Lesson]:
        qs = (
            Lesson.objects.filter(center_id=center_id)
            .select_related("group", "group__course", "group__branch")
            .order_by("-lesson_date", "-start_time")
        )
        if teacher_id is not None:
            qs = qs.filter(group__teacher_id=teacher_id)
        if group_id is not None:
            qs = qs.filter(group_id=group_id)
        if lesson_date is not None:
            qs = qs.filter(lesson_date=lesson_date)
        if branch_id is not None:
            qs = qs.filter(group__branch_id=branch_id)
        return qs

    def get_by_id_in_center(
        self,
        *,
        lesson_id: UUID,
        center_id: UUID,
        teacher_id: UUID | None = None,
    ) -> Lesson | None:
        qs = Lesson.objects.filter(id=lesson_id, center_id=center_id).select_related(
            "group", "group__branch"
        )
        if teacher_id is not None:
            qs = qs.filter(group__teacher_id=teacher_id)
        return qs.first()

    def get_existing_dates(
        self,
        *,
        center_id: UUID,
        group_id: UUID,
        start_date: date,
        end_date: date,
        start_time: time,
    ) -> set[date]:
        return set(
            Lesson.objects.filter(
                center_id=center_id,
                group_id=group_id,
                lesson_date__gte=start_date,
                lesson_date__lte=end_date,
                start_time=start_time,
            ).values_list("lesson_date", flat=True)
        )

    def create_lesson(
        self,
        *,
        center_id: UUID,
        group_id: UUID,
        lesson_date: date,
        start_time: time,
        end_time: time,
    ) -> Lesson:
        lesson = Lesson.objects.create(
            center_id=center_id,
            group_id=group_id,
            lesson_date=lesson_date,
            start_time=start_time,
            end_time=end_time,
        )
        return Lesson.objects.select_related(
            "group", "group__course", "group__branch"
        ).get(id=lesson.id)

    @transaction.atomic
    def bulk_create_lessons(self, lessons: list[Lesson]) -> None:
        if lessons:
            Lesson.objects.bulk_create(lessons)
