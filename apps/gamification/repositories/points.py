from datetime import datetime
from typing import Any
from uuid import UUID

from django.db.models import Count, QuerySet, Sum
from django.shortcuts import get_object_or_404

from apps.academics.models import Group, Student
from apps.gamification.models import PointTransaction


class GamificationRepository:
    def _base_qs(
        self,
        *,
        center_id: UUID,
        group_id: UUID | None = None,
        branch_id: UUID | None = None,
        since: datetime | None = None,
    ) -> QuerySet[PointTransaction]:
        qs = PointTransaction.objects.filter(center_id=center_id)
        if group_id is not None:
            qs = qs.filter(group_id=group_id)
        if branch_id is not None:
            qs = qs.filter(student__branch_id=branch_id)
        if since is not None:
            qs = qs.filter(created_at__gte=since)
        return qs

    def get_student_in_center(self, *, student_id: UUID, center_id: UUID) -> Student:
        return get_object_or_404(Student, id=student_id, center_id=center_id)

    def get_student_by_user(self, *, user_id: UUID) -> Student | None:
        return Student.objects.filter(user_id=user_id).first()

    def get_group_in_center(self, *, group_id: UUID, center_id: UUID) -> Group:
        return get_object_or_404(Group, id=group_id, center_id=center_id)

    def get_transaction_in_center(
        self,
        *,
        tx_id: UUID,
        center_id: UUID,
    ) -> PointTransaction:
        return get_object_or_404(PointTransaction, id=tx_id, center_id=center_id)

    def create_transaction(
        self,
        *,
        center_id: UUID,
        student_id: UUID,
        group_id: UUID | None,
        points: int,
        reason: str,
        note: str,
        awarded_by_id: UUID,
    ) -> PointTransaction:
        return PointTransaction.objects.create(
            center_id=center_id,
            student_id=student_id,
            group_id=group_id,
            points=points,
            reason=reason,
            note=note,
            awarded_by_id=awarded_by_id,
        )

    def list_student_history(
        self,
        *,
        center_id: UUID,
        student_id: UUID,
        group_id: UUID | None = None,
        since: datetime | None = None,
        limit: int = 50,
    ) -> QuerySet[PointTransaction]:
        qs = (
            self._base_qs(
                center_id=center_id,
                group_id=group_id,
                since=since,
            )
            .filter(student_id=student_id)
            .select_related("student", "group", "awarded_by")
        )
        return qs[:limit]

    def get_leaderboard_rows(
        self,
        *,
        center_id: UUID,
        group_id: UUID | None = None,
        branch_id: UUID | None = None,
        since: datetime | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        qs = self._base_qs(
            center_id=center_id,
            group_id=group_id,
            branch_id=branch_id,
            since=since,
        )
        rows = (
            qs.values("student_id", "student__full_name")
            .annotate(
                total_points=Sum("points"),
                entries_count=Count("id"),
            )
            .order_by("-total_points", "student__full_name")[:limit]
        )
        return [dict(row) for row in rows]

    def get_student_groups_map(
        self,
        *,
        center_id: UUID,
        student_ids: list[UUID],
        group_id: UUID | None = None,
        since: datetime | None = None,
    ) -> dict[UUID, list[str]]:
        if not student_ids:
            return {}
        qs = (
            self._base_qs(center_id=center_id, group_id=group_id, since=since)
            .filter(student_id__in=student_ids, group_id__isnull=False)
            .values_list("student_id", "group__title")
            .distinct()
        )
        result: dict[UUID, list[str]] = {}
        for student_id, group_title in qs:
            if not group_title:
                continue
            titles = result.setdefault(student_id, [])
            if group_title not in titles:
                titles.append(group_title)
        return result

    def get_student_total(
        self,
        *,
        center_id: UUID,
        student_id: UUID,
        group_id: UUID | None = None,
        since: datetime | None = None,
    ) -> int:
        qs = self._base_qs(
            center_id=center_id,
            group_id=group_id,
            since=since,
        ).filter(student_id=student_id)
        return int(qs.aggregate(total=Sum("points"))["total"] or 0)

    def get_ranked_student_ids(
        self,
        *,
        center_id: UUID,
        group_id: UUID | None = None,
        since: datetime | None = None,
    ) -> list[UUID]:
        qs = self._base_qs(center_id=center_id, group_id=group_id, since=since)
        return list(
            qs.values("student_id")
            .annotate(total_points=Sum("points"))
            .order_by("-total_points")
            .values_list("student_id", flat=True),
        )
