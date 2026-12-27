from datetime import datetime
from typing import Any
from uuid import UUID

from django.db.models import QuerySet, Sum
from django.utils import timezone

from apps.gamification.models import PointTransaction


def get_current_month_start() -> datetime:
    now = timezone.localtime(timezone.now())
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def filter_by_period(
    queryset: QuerySet[PointTransaction],
    period: str,
) -> QuerySet[PointTransaction]:
    if period == "month":
        return queryset.filter(created_at__gte=get_current_month_start())
    return queryset


def build_leaderboard(
    *,
    center_id: UUID,
    group_id: UUID | None = None,
    period: str = "month",
    limit: int = 10,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    qs = PointTransaction.objects.filter(center_id=center_id)
    if group_id is not None:
        qs = qs.filter(group_id=group_id)
    qs = filter_by_period(qs, period)

    rows = (
        qs.values("student_id", "student__full_name")
        .annotate(total_points=Sum("points"))
        .order_by("-total_points", "student__full_name")
    )

    entries: list[dict[str, Any]] = []
    for idx, row in enumerate(rows[:limit], start=1):
        total = int(row["total_points"] or 0)
        entries.append(
            {
                "rank": idx,
                "student_id": str(row["student_id"]),
                "full_name": str(row["student__full_name"]),
                "total_points": total,
            }
        )

    return entries[:3], entries


def get_student_totals(
    *,
    center_id: UUID,
    student_id: UUID,
    group_id: UUID | None = None,
) -> tuple[int, int]:
    qs = PointTransaction.objects.filter(
        center_id=center_id,
        student_id=student_id,
    )
    if group_id is not None:
        qs = qs.filter(group_id=group_id)

    all_time_raw = qs.aggregate(total=Sum("points"))["total"]
    month_raw = qs.filter(created_at__gte=get_current_month_start()).aggregate(
        total=Sum("points")
    )["total"]
    return int(month_raw or 0), int(all_time_raw or 0)


def get_student_rank(
    *,
    center_id: UUID,
    student_id: UUID,
    group_id: UUID | None = None,
    period: str = "month",
) -> int | None:
    qs = PointTransaction.objects.filter(center_id=center_id)
    if group_id is not None:
        qs = qs.filter(group_id=group_id)
    qs = filter_by_period(qs, period)

    rows = (
        qs.values("student_id")
        .annotate(total_points=Sum("points"))
        .order_by("-total_points")
    )
    for idx, row in enumerate(rows, start=1):
        if row["student_id"] == student_id:
            return idx
    return None
