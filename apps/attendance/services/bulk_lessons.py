from datetime import date, time, timedelta
from uuid import UUID

from django.db import transaction
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.academics.models import Group
from apps.attendance.models import Lesson
from apps.users.models import CustomUser, UserRole


def bulk_generate_lessons(
    *,
    actor: CustomUser,
    group_id: UUID,
    start_date: date,
    end_date: date,
    weekdays: list[int],
    start_time: time,
    end_time: time,
) -> dict[str, int]:
    if start_date > end_date:
        raise ValidationError(
            {"end_date": "Tugash sanasi boshlanish sanasidan kichik bo'lmasligi kerak."}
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

    try:
        group = Group.objects.get(id=group_id, center=actor.center)
    except Group.DoesNotExist as exc:
        raise ValidationError({"group_id": "Guruh topilmadi."}) from exc

    if actor.role != UserRole.DIRECTOR and group.branch_id != actor.branch_id:
        raise PermissionDenied("Bu guruh uchun dars yaratishga ruxsatingiz yo'q.")

    existing_dates = set(
        Lesson.objects.filter(
            center=actor.center,
            group=group,
            lesson_date__gte=start_date,
            lesson_date__lte=end_date,
            start_time=start_time,
        ).values_list("lesson_date", flat=True)
    )

    to_create: list[Lesson] = []
    skipped_count = 0
    current = start_date

    while current <= end_date:
        if current.weekday() in unique_days:
            if current in existing_dates:
                skipped_count += 1
            else:
                to_create.append(
                    Lesson(
                        center=actor.center,
                        group=group,
                        lesson_date=current,
                        start_time=start_time,
                        end_time=end_time,
                    )
                )
        current += timedelta(days=1)

    with transaction.atomic():
        if to_create:
            Lesson.objects.bulk_create(to_create)

    return {
        "created_count": len(to_create),
        "skipped_count": skipped_count,
    }
