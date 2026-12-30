from typing import Any

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.gamification.containers import get_gamification_service
from apps.gamification.serializers import (
    AwardPointSerializer,
    PointTransactionSerializer,
)
from apps.gamification.views.base import BaseGamificationView


class AwardPointsView(BaseGamificationView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        actor = self.get_actor(request)
        center = self.require_center(actor)

        serializer = AwardPointSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data: dict[str, Any] = serializer.validated_data

        tx, month_total, all_time_total = get_gamification_service().award_points(
            actor=actor,
            center=center,
            student_id=data["student_id"],
            group_id=data.get("group_id"),
            points=int(data["points"]),
            reason=str(data["reason"]),
            note=str(data.get("note", "")),
        )
        return Response(
            {
                "transaction": PointTransactionSerializer(tx).data,
                "month_total": month_total,
                "all_time_total": all_time_total,
            },
            status=status.HTTP_201_CREATED,
        )
