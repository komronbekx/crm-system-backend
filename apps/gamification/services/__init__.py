from typing import Any
from uuid import UUID

from apps.gamification.containers import get_gamification_service
from apps.gamification.services.gamification import (
    GamificationService,
    get_current_month_start,
)


def build_leaderboard(
    *,
    center_id: UUID,
    group_id: UUID | None = None,
    period: str = "month",
    limit: int = 10,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    return get_gamification_service().build_leaderboard(
        center_id=center_id,
        group_id=group_id,
        period=period,
        limit=limit,
    )


def get_student_totals(
    *,
    center_id: UUID,
    student_id: UUID,
    group_id: UUID | None = None,
) -> tuple[int, int]:
    return get_gamification_service().get_student_totals(
        center_id=center_id,
        student_id=student_id,
        group_id=group_id,
    )


def get_student_rank(
    *,
    center_id: UUID,
    student_id: UUID,
    group_id: UUID | None = None,
    period: str = "month",
) -> int | None:
    return get_gamification_service().get_student_rank(
        center_id=center_id,
        student_id=student_id,
        group_id=group_id,
        period=period,
    )


__all__ = [
    "GamificationService",
    "build_leaderboard",
    "get_current_month_start",
    "get_student_rank",
    "get_student_totals",
]
