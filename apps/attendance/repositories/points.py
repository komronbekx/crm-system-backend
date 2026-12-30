from datetime import date
from uuid import UUID

from apps.gamification.models import PointReason, PointTransaction


class AttendancePointsRepository:
    def award_present_points(
        self,
        *,
        center_id: UUID,
        group_id: UUID,
        lesson_id: UUID,
        lesson_date: date,
        student_ids: list[UUID],
        awarded_by_id: UUID,
    ) -> None:
        if not student_ids:
            return
        existing = set(
            PointTransaction.objects.filter(
                center_id=center_id,
                lesson_id=lesson_id,
                reason=PointReason.ATTENDANCE,
                student_id__in=student_ids,
            ).values_list("student_id", flat=True)
        )
        rows = [
            PointTransaction(
                center_id=center_id,
                student_id=student_id,
                group_id=group_id,
                lesson_id=lesson_id,
                points=5,
                reason=PointReason.ATTENDANCE,
                note=f"Darsga keldi ({lesson_date})",
                awarded_by_id=awarded_by_id,
            )
            for student_id in student_ids
            if student_id not in existing
        ]
        if rows:
            PointTransaction.objects.bulk_create(rows)

    def revoke_absent_points(
        self,
        *,
        center_id: UUID,
        lesson_id: UUID,
        student_ids: list[UUID],
    ) -> None:
        if not student_ids:
            return
        PointTransaction.objects.filter(
            center_id=center_id,
            lesson_id=lesson_id,
            reason=PointReason.ATTENDANCE,
            student_id__in=student_ids,
        ).delete()
