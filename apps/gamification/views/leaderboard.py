from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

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

        try:
            limit = int(request.query_params.get("limit", "10"))
        except ValueError:
            limit = 10
        limit = max(3, min(limit, 50))

        top_three, entries = get_gamification_service().build_leaderboard(
            center_id=center.id,
            group_id=group_id,
            period=period,
            limit=limit,
        )
        return Response(
            {
                "period": period,
                "group_id": str(group_id) if group_id is not None else None,
                "top_three": top_three,
                "entries": entries,
            }
        )
