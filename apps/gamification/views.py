from typing import Any
from uuid import UUID

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import Group, Student
from apps.gamification.models import PointTransaction
from apps.gamification.serializers import (
    AwardPointSerializer,
    PointTransactionSerializer,
)
from apps.gamification.services import (
    build_leaderboard,
    filter_by_period,
    get_student_rank,
    get_student_totals,
)
from apps.users.models import Center, CustomUser

AWARD_ALLOWED_ROLES = {"director", "admin", "teacher"}
ADMIN_ROLES = {"director", "admin"}


def _get_user_role(user: CustomUser) -> str:
    return str(getattr(user, "role", "")).lower()


def _get_user_center(user: CustomUser) -> Center | None:
    center = getattr(user, "center", None)
    if isinstance(center, Center):
        return center
    return None


def _parse_uuid(raw: str | None) -> UUID | None:
    if not raw:
        return None
    try:
        return UUID(raw)
    except ValueError:
        return None


class AwardPointsView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, CustomUser):
            return Response(
                {"detail": "Avtorizatsiya talab qilinadi."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        role = _get_user_role(user)
        if role not in AWARD_ALLOWED_ROLES:
            return Response(
                {"detail": "Ball berish uchun ruxsatingiz yo'q."},
                status=status.HTTP_403_FORBIDDEN,
            )

        center = _get_user_center(user)
        if center is None:
            return Response(
                {"detail": "O'quv markaz topilmadi."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AwardPointSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data: dict[str, Any] = serializer.validated_data

        student = get_object_or_404(
            Student,
            id=data["student_id"],
            center_id=center.id,
        )

        group: Group | None = None
        group_id: UUID | None = data.get("group_id")
        if group_id is not None:
            group = get_object_or_404(
                Group,
                id=group_id,
                center_id=center.id,
            )
            if role == "teacher" and group.teacher_id != user.id:
                return Response(
                    {"detail": "Faqat o'z guruhingizdagi o'quvchiga ball bera olasiz."},
                    status=status.HTTP_403_FORBIDDEN,
                )
        elif role == "teacher":
            return Response(
                {"detail": "O'qituvchi ball berishda guruhni tanlashi kerak."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        tx = PointTransaction.objects.create(
            center_id=center.id,
            student_id=student.id,
            group_id=group.id if group is not None else None,
            points=int(data["points"]),
            reason=str(data["reason"]),
            note=str(data.get("note", "")).strip(),
            awarded_by_id=user.id,
        )

        month_total, all_time_total = get_student_totals(
            center_id=center.id,
            student_id=student.id,
            group_id=group.id if group is not None else None,
        )
        return Response(
            {
                "transaction": PointTransactionSerializer(tx).data,
                "month_total": month_total,
                "all_time_total": all_time_total,
            },
            status=status.HTTP_201_CREATED,
        )


class LeaderboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, CustomUser):
            return Response(
                {"detail": "Avtorizatsiya talab qilinadi."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        center = _get_user_center(user)
        if center is None:
            return Response(
                {"detail": "O'quv markaz topilmadi."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        period = request.query_params.get("period", "month").lower()
        if period not in {"month", "all"}:
            period = "month"

        raw_group_id = request.query_params.get("group_id")
        group_id = _parse_uuid(raw_group_id)
        if raw_group_id and group_id is None:
            return Response(
                {"detail": "group_id noto'g'ri formatda."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if group_id is not None:
            get_object_or_404(Group, id=group_id, center_id=center.id)

        try:
            limit = int(request.query_params.get("limit", "10"))
        except ValueError:
            limit = 10
        limit = max(3, min(limit, 50))

        top_three, entries = build_leaderboard(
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


class StudentPointHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request, student_id: UUID) -> Response:
        user = request.user
        if not isinstance(user, CustomUser):
            return Response(
                {"detail": "Avtorizatsiya talab qilinadi."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        center = _get_user_center(user)
        if center is None:
            return Response(
                {"detail": "O'quv markaz topilmadi."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        student = get_object_or_404(Student, id=student_id, center_id=center.id)
        role = _get_user_role(user)
        if role == "student" and student.user_id != user.id:
            return Response(
                {"detail": "Ruxsat berilmagan."},
                status=status.HTTP_403_FORBIDDEN,
            )

        period = request.query_params.get("period", "all").lower()
        if period not in {"month", "all"}:
            period = "all"

        group_id = _parse_uuid(request.query_params.get("group_id"))
        qs = PointTransaction.objects.filter(
            center_id=center.id,
            student_id=student.id,
        ).select_related("student", "group", "awarded_by")
        if group_id is not None:
            qs = qs.filter(group_id=group_id)
        qs = filter_by_period(qs, period)[:50]

        month_total, all_time_total = get_student_totals(
            center_id=center.id,
            student_id=student.id,
            group_id=group_id,
        )
        return Response(
            {
                "student_id": str(student.id),
                "month_total": month_total,
                "all_time_total": all_time_total,
                "transactions": PointTransactionSerializer(qs, many=True).data,
            }
        )


class PointTransactionDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request: Request, pk: UUID) -> Response:
        user = request.user
        if not isinstance(user, CustomUser):
            return Response(
                {"detail": "Avtorizatsiya talab qilinadi."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        center = _get_user_center(user)
        if center is None:
            return Response(
                {"detail": "O'quv markaz topilmadi."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        tx = get_object_or_404(PointTransaction, id=pk, center_id=center.id)
        role = _get_user_role(user)
        if role not in ADMIN_ROLES and tx.awarded_by_id != user.id:
            return Response(
                {"detail": "Bu yozuvni o'chirishga ruxsatingiz yo'q."},
                status=status.HTTP_403_FORBIDDEN,
            )

        tx.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MyGamificationStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, CustomUser):
            return Response(
                {"detail": "Avtorizatsiya talab qilinadi."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        student = Student.objects.filter(user_id=user.id).first()
        if student is None:
            return Response(
                {"detail": "O'quvchi profili topilmadi."},
                status=status.HTTP_404_NOT_FOUND,
            )

        month_total, all_time_total = get_student_totals(
            center_id=student.center_id,
            student_id=student.id,
        )
        month_rank = get_student_rank(
            center_id=student.center_id,
            student_id=student.id,
            period="month",
        )
        all_time_rank = get_student_rank(
            center_id=student.center_id,
            student_id=student.id,
            period="all",
        )
        recent = (
            PointTransaction.objects.filter(
                center_id=student.center_id,
                student_id=student.id,
            )
            .select_related("student", "group", "awarded_by")[:20]
        )

        return Response(
            {
                "student_id": str(student.id),
                "month_total": month_total,
                "all_time_total": all_time_total,
                "month_rank": month_rank,
                "all_time_rank": all_time_rank,
                "recent_transactions": PointTransactionSerializer(
                    recent, many=True
                ).data,
            }
        )
