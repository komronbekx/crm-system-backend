from drf_spectacular.utils import OpenApiParameter, extend_schema

from apps.academics.serializers import (
    CourseReadSerializer,
    CourseWriteSerializer,
    EnrollmentCreateSerializer,
    EnrollmentFilterSerializer,
    EnrollmentReadSerializer,
    EnrollmentUpdateSerializer,
    GroupReadSerializer,
    GroupWriteSerializer,
    StudentReadSerializer,
    StudentWriteSerializer,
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

student_list_schema = extend_schema(
    tags=["Students"],
    summary="Markaz o'quvchilari ro'yxati",
    parameters=[
        OpenApiParameter(
            name="search",
            type=str,
            required=False,
            description="Ism yoki telefon raqami bo'yicha qidiruv",
        )
    ],
    responses={200: StudentReadSerializer(many=True)},
)

student_create_schema = extend_schema(
    tags=["Students"],
    summary="Yangi o'quvchi qo'shish",
    request=StudentWriteSerializer,
    responses={201: StudentReadSerializer},
)

student_detail_schema = extend_schema(
    tags=["Students"],
    summary="O'quvchi tafsiloti",
    responses={200: StudentReadSerializer},
)

student_update_schema = extend_schema(
    tags=["Students"],
    summary="O'quvchini tahrirlash",
    request=StudentWriteSerializer,
    responses={200: StudentReadSerializer},
)

enrollment_list_schema = extend_schema(
    tags=["Enrollments"],
    summary="Guruhga yozilishlar ro'yxati",
    parameters=[EnrollmentFilterSerializer],
    responses={200: EnrollmentReadSerializer(many=True)},
)

enrollment_create_schema = extend_schema(
    tags=["Enrollments"],
    summary="O'quvchini guruhga yozish",
    request=EnrollmentCreateSerializer,
    responses={201: EnrollmentReadSerializer},
)

enrollment_detail_schema = extend_schema(
    tags=["Enrollments"],
    summary="Yozilish tafsiloti",
    responses={200: EnrollmentReadSerializer},
)

enrollment_update_schema = extend_schema(
    tags=["Enrollments"],
    summary="Yozilish holati yoki chegirmani yangilash",
    request=EnrollmentUpdateSerializer,
    responses={200: EnrollmentReadSerializer},
)
