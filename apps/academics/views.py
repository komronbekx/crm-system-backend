from uuid import UUID

from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import GenericAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.academics.group_detail_serializers import GroupDetailSerializer
from apps.academics.services.group_detail import get_group_detail

from apps.academics.containers import (
    get_course_service,
    get_enrollment_service,
    get_group_service,
    get_student_service,
)
from apps.academics.models import Course, Enrollment, EnrollmentStatus, Group, Student
from apps.academics.permissions import IsDirectorOrAdminOrReadOnly
from apps.academics.schemas import (
    course_create_schema,
    course_detail_schema,
    course_list_schema,
    course_update_schema,
    enrollment_create_schema,
    enrollment_detail_schema,
    enrollment_list_schema,
    enrollment_update_schema,
    group_create_schema,
    group_detail_schema,
    group_list_schema,
    group_update_schema,
    student_create_schema,
    student_detail_schema,
    student_list_schema,
    student_update_schema,
)
from apps.academics.serializers import (
    CourseFilterSerializer,
    CourseReadSerializer,
    CourseWriteSerializer,
    EnrollmentCreateSerializer,
    EnrollmentFilterSerializer,
    EnrollmentReadSerializer,
    EnrollmentUpdateSerializer,
    GroupFilterSerializer,
    GroupReadSerializer,
    GroupWriteSerializer,
    StudentFilterSerializer,
    StudentReadSerializer,
    StudentWriteSerializer,
)
from apps.users.models import CustomUser
from drf_spectacular.utils import extend_schema
from apps.academics.services.student_profile import get_student_profile
from apps.academics.student_profile_serializers import StudentProfileSerializer
from rest_framework.permissions import IsAuthenticated

from apps.academics.services.student_profile import (
    create_student_account,
    get_student_profile,
)
from apps.academics.student_profile_serializers import (
    StudentAccountCreateSerializer,
    StudentProfileSerializer,
)
from apps.users.models import CustomUser, UserRole


def _get_actor(request: Request) -> CustomUser:
    if not isinstance(request.user, CustomUser):
        raise PermissionDenied("Autentifikatsiya talab qilinadi.")
    return request.user


class CourseListCreateView(GenericAPIView[Course]):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)
    serializer_class = CourseReadSerializer

    @course_list_schema
    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        filter_serializer = CourseFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        branch_id = filter_serializer.validated_data.get("branch_id")

        queryset = get_course_service().list_courses(
            actor=actor,
            branch_id=branch_id,
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(
                CourseReadSerializer(page, many=True).data,
            )
        return Response(CourseReadSerializer(queryset, many=True).data)

    @course_create_schema
    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
        serializer = CourseWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        course = get_course_service().create_course(
            actor=actor,
            title=data["title"],
            description=data["description"],
            price=data["price"],
            branch_id=data.get("branch_id"),
        )
        return Response(
            CourseReadSerializer(course).data,
            status=status.HTTP_201_CREATED,
        )


class CourseDetailView(APIView):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)

    @course_detail_schema
    def get(self, request: Request, course_id: UUID) -> Response:
        actor = _get_actor(request)
        course = get_course_service().get_course(actor=actor, course_id=course_id)
        return Response(CourseReadSerializer(course).data)

    @course_update_schema
    def patch(self, request: Request, course_id: UUID) -> Response:
        actor = _get_actor(request)
        serializer = CourseWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        course = get_course_service().update_course(
            actor=actor,
            course_id=course_id,
            title=data.get("title"),
            description=data.get("description"),
            price=data.get("price"),
            branch_id=data.get("branch_id"),
        )
        return Response(CourseReadSerializer(course).data)


class GroupListCreateView(GenericAPIView[Group]):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)
    serializer_class = GroupReadSerializer

    @group_list_schema
    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        filter_serializer = GroupFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        branch_id = filter_serializer.validated_data.get("branch_id")

        queryset = get_group_service().list_groups(
            actor=actor,
            branch_id=branch_id,
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(
                GroupReadSerializer(page, many=True).data,
            )
        return Response(GroupReadSerializer(queryset, many=True).data)

    @group_create_schema
    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
        serializer = GroupWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        group = get_group_service().create_group(
            actor=actor,
            title=data["title"],
            course_id=data["course_id"],
            teacher_id=data["teacher_id"],
            branch_id=data.get("branch_id"),
        )
        return Response(
            GroupReadSerializer(group).data,
            status=status.HTTP_201_CREATED,
        )


class GroupDetailView(APIView):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)

    @group_detail_schema
    def get(self, request: Request, group_id: UUID) -> Response:
        actor = _get_actor(request)
        group = get_group_service().get_group(actor=actor, group_id=group_id)
        return Response(GroupReadSerializer(group).data)

    @group_update_schema
    def patch(self, request: Request, group_id: UUID) -> Response:
        actor = _get_actor(request)
        serializer = GroupWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        group = get_group_service().update_group(
            actor=actor,
            group_id=group_id,
            title=data.get("title"),
            course_id=data.get("course_id"),
            teacher_id=data.get("teacher_id"),
            branch_id=data.get("branch_id"),
        )
        return Response(GroupReadSerializer(group).data)


class StudentListCreateView(GenericAPIView[Student]):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)
    serializer_class = StudentReadSerializer

    @student_list_schema
    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        filter_serializer = StudentFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        filters = filter_serializer.validated_data

        queryset = get_student_service().list_students(
            actor=actor,
            search=filters.get("search") or None,
            branch_id=filters.get("branch_id"),
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(
                StudentReadSerializer(page, many=True).data,
            )
        return Response(StudentReadSerializer(queryset, many=True).data)

    @student_create_schema
    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
        serializer = StudentWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        student = get_student_service().create_student(
            actor=actor,
            full_name=data["full_name"],
            phone_number=data["phone_number"],
            branch_id=data.get("branch_id"),
        )
        return Response(
            StudentReadSerializer(student).data,
            status=status.HTTP_201_CREATED,
        )


class StudentDetailView(APIView):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)

    @student_detail_schema
    def get(self, request: Request, student_id: UUID) -> Response:
        actor = _get_actor(request)
        student = get_student_service().get_student(actor=actor, student_id=student_id)
        return Response(StudentReadSerializer(student).data)

    @student_update_schema
    def patch(self, request: Request, student_id: UUID) -> Response:
        actor = _get_actor(request)
        serializer = StudentWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        student = get_student_service().update_student(
            actor=actor,
            student_id=student_id,
            full_name=data.get("full_name"),
            phone_number=data.get("phone_number"),
            branch_id=data.get("branch_id"),
        )
        return Response(StudentReadSerializer(student).data)


class EnrollmentListCreateView(GenericAPIView[Enrollment]):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)
    serializer_class = EnrollmentReadSerializer

    @enrollment_list_schema
    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        filter_serializer = EnrollmentFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        filters = filter_serializer.validated_data

        raw_status = filters.get("status")
        queryset = get_enrollment_service().list_enrollments(
            actor=actor,
            group_id=filters.get("group_id"),
            student_id=filters.get("student_id"),
            status=EnrollmentStatus(raw_status) if raw_status is not None else None,
            branch_id=filters.get("branch_id"),
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(
                EnrollmentReadSerializer(page, many=True).data,
            )
        return Response(EnrollmentReadSerializer(queryset, many=True).data)

    @enrollment_create_schema
    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
        serializer = EnrollmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        enrollment = get_enrollment_service().create_enrollment(
            actor=actor,
            student_id=data["student_id"],
            group_id=data["group_id"],
            status=EnrollmentStatus(data["status"]),
            discount=data["discount"],
            discount_note=data["discount_note"],
            start_date=data["start_date"],
            end_date=data["end_date"],
        )
        return Response(
            EnrollmentReadSerializer(enrollment).data,
            status=status.HTTP_201_CREATED,
        )


class EnrollmentDetailView(APIView):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)

    @enrollment_detail_schema
    def get(self, request: Request, enrollment_id: UUID) -> Response:
        actor = _get_actor(request)
        enrollment = get_enrollment_service().get_enrollment(
            actor=actor,
            enrollment_id=enrollment_id,
        )
        return Response(EnrollmentReadSerializer(enrollment).data)

    @enrollment_update_schema
    def patch(self, request: Request, enrollment_id: UUID) -> Response:
        actor = _get_actor(request)
        serializer = EnrollmentUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        raw_status = data.get("status")
        clear_end_date = "end_date" in data and data["end_date"] is None

        enrollment = get_enrollment_service().update_enrollment(
            actor=actor,
            enrollment_id=enrollment_id,
            status=EnrollmentStatus(raw_status) if raw_status is not None else None,
            discount=data.get("discount"),
            discount_note=data.get("discount_note"),
            start_date=data.get("start_date"),
            end_date=data.get("end_date"),
            clear_end_date=clear_end_date,
        )
        return Response(EnrollmentReadSerializer(enrollment).data)


class StudentProfileView(APIView):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)

    @extend_schema(
        tags=["Academics"],
        summary="O'quvchining to'liq profili",
        responses={200: StudentProfileSerializer},
    )
    def get(self, request: Request, student_id: UUID) -> Response:
        actor = _get_actor(request)
        profile = get_student_profile(actor=actor, student_id=student_id)
        return Response(StudentProfileSerializer(profile).data)


class StudentAccountCreateView(APIView):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)

    @extend_schema(
        tags=["Academics"],
        summary="O'quvchiga shaxsiy kabinet yaratish",
        request=StudentAccountCreateSerializer,
    )
    def post(self, request: Request, student_id: UUID) -> Response:
        actor = _get_actor(request)
        serializer = StudentAccountCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = create_student_account(
            actor=actor,
            student_id=student_id,
            password=serializer.validated_data["password"],
        )
        return Response(
            {
                "user_id": str(user.id),
                "phone_number": user.phone_number,
                "full_name": user.full_name,
            },
            status=status.HTTP_201_CREATED,
        )


class StudentMyProfileView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        tags=["Academics"],
        summary="O'quvchining shaxsiy kabinet profili",
        responses={200: StudentProfileSerializer},
    )
    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        if actor.role != UserRole.STUDENT:
            raise PermissionDenied("Faqat o'quvchilar uchun.")
        student = getattr(actor, "student_profile", None)
        if student is None:
            raise PermissionDenied("O'quvchi profili biriktirilmagan.")
        profile = get_student_profile(actor=actor, student_id=student.id)
        return Response(StudentProfileSerializer(profile).data)


class GroupDetailInfoView(APIView):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)

    @extend_schema(
        tags=["Academics"],
        summary="Guruhning ichki sahifa ma'lumotlari",
        responses={200: GroupDetailSerializer},
    )
    def get(self, request: Request, group_id: UUID) -> Response:
        actor = _get_actor(request)
        data = get_group_detail(actor=actor, group_id=group_id)
        return Response(GroupDetailSerializer(data).data)
