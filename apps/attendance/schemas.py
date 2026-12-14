from drf_spectacular.utils import extend_schema

from apps.attendance.serializers import (
    AttendanceBulkSerializer,
    AttendanceReadSerializer,
    LessonCreateSerializer,
    LessonFilterSerializer,
    LessonReadSerializer,
)

lesson_list_schema = extend_schema(
    tags=["Attendance"],
    summary="Darslar ro'yxati",
    parameters=[LessonFilterSerializer],
    responses={200: LessonReadSerializer(many=True)},
)

lesson_create_schema = extend_schema(
    tags=["Attendance"],
    summary="Yangi dars yaratish",
    request=LessonCreateSerializer,
    responses={201: LessonReadSerializer},
)

attendance_list_schema = extend_schema(
    tags=["Attendance"],
    summary="Dars davomati ro'yxati",
    responses={200: AttendanceReadSerializer(many=True)},
)

attendance_mark_schema = extend_schema(
    tags=["Attendance"],
    summary="Dars uchun davomat belgilash",
    request=AttendanceBulkSerializer,
    responses={200: AttendanceReadSerializer(many=True)},
)
