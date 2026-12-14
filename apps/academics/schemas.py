from drf_spectacular.utils import extend_schema

from apps.academics.serializers import (
    CourseReadSerializer,
    CourseWriteSerializer,
    GroupReadSerializer,
    GroupWriteSerializer,
)

course_list_schema = extend_schema(
    tags=["Courses"],
    summary="Markaz kurslari ro'yxati",
    responses={200: CourseReadSerializer(many=True)},
)

course_create_schema = extend_schema(
    tags=["Courses"],
    summary="Yangi kurs yaratish",
    request=CourseWriteSerializer,
    responses={201: CourseReadSerializer},
)

course_detail_schema = extend_schema(
    tags=["Courses"],
    summary="Kurs tafsiloti",
    responses={200: CourseReadSerializer},
)

course_update_schema = extend_schema(
    tags=["Courses"],
    summary="Kursni yangilash",
    request=CourseWriteSerializer,
    responses={200: CourseReadSerializer},
)

group_list_schema = extend_schema(
    tags=["Groups"],
    summary="Markaz guruhlari ro'yxati",
    responses={200: GroupReadSerializer(many=True)},
)

group_create_schema = extend_schema(
    tags=["Groups"],
    summary="Yangi guruh yaratish",
    request=GroupWriteSerializer,
    responses={201: GroupReadSerializer},
)

group_detail_schema = extend_schema(
    tags=["Groups"],
    summary="Guruh tafsiloti",
    responses={200: GroupReadSerializer},
)

group_update_schema = extend_schema(
    tags=["Groups"],
    summary="Guruhni yangilash",
    request=GroupWriteSerializer,
    responses={200: GroupReadSerializer},
)
