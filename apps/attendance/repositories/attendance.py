from uuid import UUID

from django.db import transaction
from django.db.models import QuerySet

from apps.attendance.models import Attendance, AttendanceStatus
from apps.core.repositories import BaseRepository


class AttendanceRepository(BaseRepository):
    model = Attendance

    def list_by_lesson(
        self,
        *,
        lesson_id: UUID,
        center_id: UUID,
    ) -> QuerySet[Attendance]:
        return (
            Attendance.objects.filter(lesson_id=lesson_id, center_id=center_id)
            .select_related("student")
            .order_by("student__full_name")
        )

    @transaction.atomic
    def upsert_bulk(
        self,
        *,
        center_id: UUID,
        lesson_id: UUID,
        items: list[tuple[UUID, AttendanceStatus]],
    ) -> list[Attendance]:
        results: list[Attendance] = []
        for student_id, status in items:
            attendance, _ = Attendance.objects.update_or_create(
                student_id=student_id,
                lesson_id=lesson_id,
                defaults={
                    "status": status,
                    "center_id": center_id,
                },
            )
            results.append(attendance)
        return list(
            Attendance.objects.filter(
                id__in=[item.id for item in results]
            )
            .select_related("student")
            .order_by("student__full_name")
        )
