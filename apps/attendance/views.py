from uuid import UUID

from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import GenericAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.attendance.bulk_serializers import (
    BulkLessonGenerateResultSerializer,
    BulkLessonGenerateSerializer,
)
from apps.attendance.containers import get_attendance_service, get_lesson_service
from apps.attendance.models import AttendanceStatus, Lesson
from apps.attendance.permissions import IsAttendanceEditorOrAccountantReadOnly
from apps.attendance.schemas import (
    attendance_list_schema,
    attendance_mark_schema,
    lesson_create_schema,
    lesson_list_schema,
)
from apps.attendance.serializers import (
    AttendanceBulkSerializer,
    AttendanceReadSerializer,
    LessonCreateSerializer,
    LessonFilterSerializer,
    LessonReadSerializer,
)
from apps.attendance.services.bulk_lessons import bulk_generate_lessons
from apps.users.models import CustomUser


def _get_actor(request: Request) -> CustomUser:
    if not isinstance(request.user, CustomUser):
        raise PermissionDenied("Autentifikatsiya talab qilinadi.")
    return request.user


class LessonListCreateView(GenericAPIView[Lesson]):
    permission_classes = (IsAttendanceEditorOrAccountantReadOnly,)
    serializer_class = LessonReadSerializer

    @lesson_list_schema
    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        filter_serializer = LessonFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        filters = filter_serializer.validated_data

        queryset = get_lesson_service().list_lessons(
            actor=actor,
            group_id=filters.get("group_id"),
            lesson_date=filters.get("lesson_date"),
            branch_id=filters.get("branch_id"),
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(
                LessonReadSerializer(page, many=True).data,
            )
        return Response(LessonReadSerializer(queryset, many=True).data)

    @lesson_create_schema
    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
        serializer = LessonCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        lesson = get_lesson_service().create_lesson(
            actor=actor,
            group_id=data["group_id"],
            lesson_date=data["lesson_date"],
            start_time=data["start_time"],
            end_time=data["end_time"],
        )
        return Response(
            LessonReadSerializer(lesson).data,
            status=status.HTTP_201_CREATED,
        )


class LessonBulkGenerateView(APIView):
    permission_classes = (IsAttendanceEditorOrAccountantReadOnly,)

    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
        serializer = BulkLessonGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        result = bulk_generate_lessons(
            actor=actor,
            group_id=data["group_id"],
            start_date=data["start_date"],
            end_date=data["end_date"],
            weekdays=data["weekdays"],
            start_time=data["start_time"],
            end_time=data["end_time"],
        )
        return Response(
            BulkLessonGenerateResultSerializer(result).data,
            status=status.HTTP_201_CREATED,
        )


class LessonAttendanceView(APIView):
    permission_classes = (IsAttendanceEditorOrAccountantReadOnly,)

    @attendance_list_schema
    def get(self, request: Request, lesson_id: UUID) -> Response:
        actor = _get_actor(request)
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
        actor = _get_actor(request)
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
