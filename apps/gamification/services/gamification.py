from datetime import datetime
from typing import Any
from uuid import UUID

from django.db.models import QuerySet
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.gamification.models import PointTransaction
from apps.gamification.repositories import GamificationRepository
from apps.users.models import Center, CustomUser

AWARD_ALLOWED_ROLES = {"director", "admin", "teacher"}
ADMIN_ROLES = {"director", "admin"}


def get_current_month_start() -> datetime:
    now = timezone.localtime(timezone.now())
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


class GamificationService:
    def __init__(self, repository: GamificationRepository) -> None:
        self._repository = repository

    @staticmethod
    def _since_for_period(period: str) -> datetime | None:
        return get_current_month_start() if period == "month" else None

    def award_points(
        self,
        *,
        actor: CustomUser,
        center: Center,
        student_id: UUID,
        group_id: UUID | None,
        points: int,
        reason: str,
        note: str,
    ) -> tuple[PointTransaction, int, int]:
        role = str(getattr(actor, "role", "")).lower()
        if role not in AWARD_ALLOWED_ROLES:
            raise PermissionDenied("Ball berish uchun ruxsatingiz yo'q.")

        student = self._repository.get_student_in_center(
            student_id=student_id, center_id=center.id
        )
        resolved_group_id: UUID | None = None
        if group_id is not None:
            group = self._repository.get_group_in_center(
                group_id=group_id, center_id=center.id
            )
            if role == "teacher" and group.teacher_id != actor.id:
                raise PermissionDenied(
                    "Faqat o'z guruhingizdagi o'quvchiga ball bera olasiz."
                )
            resolved_group_id = group.id
        elif role == "teacher":
            raise ValidationError("O'qituvchi ball berishda guruhni tanlashi kerak.")

        tx = self._repository.create_transaction(
            center_id=center.id,
            student_id=student.id,
            group_id=resolved_group_id,
            points=points,
            reason=reason,
            note=note.strip(),
            awarded_by_id=actor.id,
        )
        month_total, all_time_total = self.get_student_totals(
            center_id=center.id,
            student_id=student.id,
            group_id=resolved_group_id,
        )
        return tx, month_total, all_time_total

    def build_leaderboard(
        self,
        *,
        center_id: UUID,
        group_id: UUID | None = None,
        branch_id: UUID | None = None,
        period: str = "month",
        limit: int = 10,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        if group_id is not None:
            self._repository.get_group_in_center(group_id=group_id, center_id=center_id)
        since = self._since_for_period(period)
        rows = self._repository.get_leaderboard_rows(
            center_id=center_id,
            group_id=group_id,
            branch_id=branch_id,
            since=since,
            limit=limit,
        )
        student_ids = [row["student_id"] for row in rows]
        groups_map = self._repository.get_student_groups_map(
            center_id=center_id,
            student_ids=student_ids,
            group_id=group_id,
            since=since,
        )
        entries: list[dict[str, Any]] = [
            {
                "rank": idx,
                "student_id": str(row["student_id"]),
                "full_name": str(row["student__full_name"]),
                "total_points": int(row["total_points"] or 0),
                "entries_count": int(row["entries_count"] or 0),
                "groups": groups_map.get(row["student_id"], []),
            }
            for idx, row in enumerate(rows, start=1)
        ]
        return entries[:3], entries

    def get_student_history(
        self,
        *,
        actor: CustomUser,
        center: Center,
        student_id: UUID,
        group_id: UUID | None,
        period: str,
    ) -> tuple[QuerySet[PointTransaction], int, int]:
        student = self._repository.get_student_in_center(
            student_id=student_id, center_id=center.id
        )
        role = str(getattr(actor, "role", "")).lower()
        if role == "student" and student.user_id != actor.id:
            raise PermissionDenied("Ruxsat berilmagan.")

        qs = self._repository.list_student_history(
            center_id=center.id,
            student_id=student.id,
            group_id=group_id,
            since=self._since_for_period(period),
            limit=50,
        )
        month_total, all_time_total = self.get_student_totals(
            center_id=center.id,
            student_id=student.id,
            group_id=group_id,
        )
        return qs, month_total, all_time_total

    def delete_transaction(
        self,
        *,
        actor: CustomUser,
        center: Center,
        tx_id: UUID,
    ) -> None:
        tx = self._repository.get_transaction_in_center(
            tx_id=tx_id, center_id=center.id
        )
        role = str(getattr(actor, "role", "")).lower()
        if role not in ADMIN_ROLES and tx.awarded_by_id != actor.id:
            raise PermissionDenied("Bu yozuvni o'chirishga ruxsatingiz yo'q.")
        tx.delete()

    def get_my_stats(
        self,
        *,
        actor: CustomUser,
    ) -> tuple[UUID, int, int, int | None, int | None, QuerySet[PointTransaction]]:
        student = self._repository.get_student_by_user(user_id=actor.id)
        if student is None:
            raise NotFound("O'quvchi profili topilmadi.")
        month_total, all_time_total = self.get_student_totals(
            center_id=student.center_id, student_id=student.id
        )
        month_rank = self.get_student_rank(
            center_id=student.center_id, student_id=student.id, period="month"
        )
        all_time_rank = self.get_student_rank(
            center_id=student.center_id, student_id=student.id, period="all"
        )
        recent = self._repository.list_student_history(
            center_id=student.center_id, student_id=student.id, limit=20
        )
        return (
            student.id,
            month_total,
            all_time_total,
            month_rank,
            all_time_rank,
            recent,
        )

    def get_student_totals(
        self,
        *,
        center_id: UUID,
        student_id: UUID,
        group_id: UUID | None = None,
    ) -> tuple[int, int]:
        month_total = self._repository.get_student_total(
            center_id=center_id,
            student_id=student_id,
            group_id=group_id,
            since=get_current_month_start(),
        )
        all_time_total = self._repository.get_student_total(
            center_id=center_id,
            student_id=student_id,
            group_id=group_id,
        )
        return month_total, all_time_total

    def get_student_rank(
        self,
        *,
        center_id: UUID,
        student_id: UUID,
        group_id: UUID | None = None,
        period: str = "month",
    ) -> int | None:
        ranked_ids = self._repository.get_ranked_student_ids(
            center_id=center_id,
            group_id=group_id,
            since=self._since_for_period(period),
        )
        for idx, sid in enumerate(ranked_ids, start=1):
            if sid == student_id:
                return idx
        return None
