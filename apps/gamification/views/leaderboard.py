from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.branches.helpers import resolve_effective_branch_id
from apps.gamification.containers import get_gamification_service
from apps.gamification.views.base import BaseGamificationView


class LeaderboardView(BaseGamificationView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        actor = self.get_actor(request)
        center = self.require_center(actor)

        period = request.query_params.get("period", "month").lower()
        if period not in {"month", "all"}:
            period = "month"

        raw_group_id = request.query_params.get("group_id")
        group_id = self.parse_uuid(raw_group_id)
        if raw_group_id and group_id is None:
            return Response(
                {"detail": "group_id noto'g'ri formatda."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_branch_id = request.query_params.get("branch_id")
        requested_branch_id = self.parse_uuid(raw_branch_id)
        if raw_branch_id and requested_branch_id is None:
            return Response(
                {"detail": "branch_id noto'g'ri formatda."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=requested_branch_id,
        )

        try:
            limit = int(request.query_params.get("limit", "10"))
        except ValueError:
            limit = 10
        limit = max(3, min(limit, 100))

        top_three, entries = get_gamification_service().build_leaderboard(
            center_id=center.id,
            group_id=group_id,
            branch_id=effective_branch_id,
            period=period,
            limit=limit,
        )
        return Response(
            {
                "period": period,
                "group_id": str(group_id) if group_id is not None else None,
                "branch_id": (
                    str(effective_branch_id)
                    if effective_branch_id is not None
                    else None
                ),
                "top_three": top_three,
                "entries": entries,
            }
        )
