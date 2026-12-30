from uuid import UUID

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.gamification.containers import get_gamification_service
from apps.gamification.serializers import PointTransactionSerializer
from apps.gamification.views.base import BaseGamificationView


class StudentPointHistoryView(BaseGamificationView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request, student_id: UUID) -> Response:
        actor = self.get_actor(request)
        center = self.require_center(actor)

        period = request.query_params.get("period", "all").lower()
        if period not in {"month", "all"}:
            period = "all"
        group_id = self.parse_uuid(request.query_params.get("group_id"))

        qs, month_total, all_time_total = (
            get_gamification_service().get_student_history(
                actor=actor,
                center=center,
                student_id=student_id,
                group_id=group_id,
                period=period,
            )
        )
        return Response(
            {
                "student_id": str(student_id),
                "month_total": month_total,
                "all_time_total": all_time_total,
                "transactions": PointTransactionSerializer(qs, many=True).data,
            }
        )


class PointTransactionDeleteView(BaseGamificationView):
    permission_classes = [IsAuthenticated]

    def delete(self, request: Request, pk: UUID) -> Response:
        actor = self.get_actor(request)
        center = self.require_center(actor)
        get_gamification_service().delete_transaction(
            actor=actor, center=center, tx_id=pk
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class MyGamificationStatsView(BaseGamificationView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        actor = self.get_actor(request)
        student_id, month_total, all_time_total, month_rank, all_time_rank, recent = (
            get_gamification_service().get_my_stats(actor=actor)
        )
        return Response(
            {
                "student_id": str(student_id),
                "month_total": month_total,
                "all_time_total": all_time_total,
                "month_rank": month_rank,
                "all_time_rank": all_time_rank,
                "recent_transactions": PointTransactionSerializer(
                    recent, many=True
                ).data,
            }
        )
