from uuid import UUID

from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.attendance.containers import get_attendance_service
from apps.attendance.models import AttendanceStatus
from apps.attendance.permissions import IsAttendanceEditorOrAccountantReadOnly
from apps.attendance.schemas import attendance_list_schema, attendance_mark_schema
from apps.attendance.serializers import (
    AttendanceBulkSerializer,
    AttendanceReadSerializer,
)
from apps.attendance.views.base import get_actor


class LessonAttendanceView(APIView):
    permission_classes = (IsAttendanceEditorOrAccountantReadOnly,)

    @attendance_list_schema
    def get(self, request: Request, lesson_id: UUID) -> Response:
        actor = get_actor(request)
        queryset = get_attendance_service().list_lesson_attendance(
            actor=actor,
            lesson_id=lesson_id,
        )
        return Response(
            AttendanceReadSerializer(queryset, many=True).data,
            status=status.HTTP_200_OK,
        )

    @attendance_mark_schema
    def post(self, request: Request, lesson_id: UUID) -> Response:
        actor = get_actor(request)
        serializer = AttendanceBulkSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        raw_items = serializer.validated_data["items"]
        items: list[tuple[UUID, AttendanceStatus]] = [
            (item["student_id"], AttendanceStatus(item["status"]))
            for item in raw_items
        ]

        attendances = get_attendance_service().mark_attendance(
            actor=actor,
            lesson_id=lesson_id,
            items=items,
        )
        return Response(
            AttendanceReadSerializer(attendances, many=True).data,
            status=status.HTTP_200_OK,
        )
