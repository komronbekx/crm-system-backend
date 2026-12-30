from datetime import date, time, timedelta
from uuid import UUID

from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.academics.repositories import GroupRepository
from apps.attendance.models import Lesson
from apps.attendance.repositories import LessonRepository
from apps.attendance.services.common import require_center_id
from apps.users.models import CustomUser, UserRole


class BulkLessonService:
    def __init__(
        self,
        lesson_repository: LessonRepository,
        group_repository: GroupRepository,
    ) -> None:
        self._lesson_repository = lesson_repository
        self._group_repository = group_repository

    def generate(
        self,
        *,
        actor: CustomUser,
        group_id: UUID,
        start_date: date,
        end_date: date,
        weekdays: list[int],
        start_time: time,
        end_time: time,
    ) -> dict[str, int]:
        center_id = require_center_id(actor)
        if start_date > end_date:
            raise ValidationError(
                {
                    "end_date": "Tugash sanasi boshlanish sanasidan kichik bo'lmasligi kerak."
                }
            )
        if (end_date - start_date).days > 180:
            raise ValidationError(
                {"end_date": "Bir martada maksimal 180 kunlik jadval yaratish mumkin."}
            )
        if start_time >= end_time:
            raise ValidationError(
                {"end_time": "Tugash vaqti boshlanish vaqtidan keyin bo'lishi kerak."}
            )
        unique_days = sorted({d for d in weekdays if 0 <= d <= 6})
        if not unique_days:
            raise ValidationError({"weekdays": "Kamida bitta hafta kunini tanlang."})

        group = self._group_repository.get_by_id_in_center(
            group_id=group_id,
            center_id=center_id,
        )
        if group is None:
            raise ValidationError({"group_id": "Guruh topilmadi."})
        if actor.role != UserRole.DIRECTOR and group.branch_id != actor.branch_id:
            raise PermissionDenied("Bu guruh uchun dars yaratishga ruxsatingiz yo'q.")

        existing = self._lesson_repository.get_existing_dates(
            center_id=center_id,
            group_id=group.id,
            start_date=start_date,
            end_date=end_date,
            start_time=start_time,
        )
        to_create: list[Lesson] = []
        skipped = 0
        current = start_date
        while current <= end_date:
            if current.weekday() in unique_days:
                if current in existing:
                    skipped += 1
                else:
                    to_create.append(
                        Lesson(
                            center_id=center_id,
                            group_id=group.id,
                            lesson_date=current,
                            start_time=start_time,
                            end_time=end_time,
                        )
                    )
            current += timedelta(days=1)

        self._lesson_repository.bulk_create_lessons(to_create)
        return {"created_count": len(to_create), "skipped_count": skipped}
