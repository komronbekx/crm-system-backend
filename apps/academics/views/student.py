from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.containers import get_student_service
from apps.academics.models import Student
from apps.academics.permissions import IsDirectorOrAdminOrReadOnly
from apps.academics.schemas import (
    student_create_schema,
    student_detail_schema,
    student_list_schema,
    student_update_schema,
)
from apps.academics.serializers import (
    StudentFilterSerializer,
    StudentReadSerializer,
    StudentWriteSerializer,
)
from apps.academics.serializers.student_profile import (
    StudentAccountCreateSerializer,
    StudentProfileSerializer,
)
from apps.academics.services.student_profile import (
    create_student_account,
    get_student_profile,
)
from apps.academics.views.base import get_actor
from apps.core.limits import ensure_center_limit
from apps.users.models import UserRole


class StudentListCreateView(GenericAPIView[Student]):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)
    serializer_class = StudentReadSerializer

    @student_list_schema
    def get(self, request: Request) -> Response:
        actor = get_actor(request)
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
        actor = get_actor(request)
        serializer = StudentWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if actor.center is not None:
            ensure_center_limit(actor.center, "students")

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
        actor = get_actor(request)
        student = get_student_service().get_student(actor=actor, student_id=student_id)
        return Response(StudentReadSerializer(student).data)

    @student_update_schema
    def patch(self, request: Request, student_id: UUID) -> Response:
        actor = get_actor(request)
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


class StudentProfileView(APIView):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)

    @extend_schema(
        tags=["Academics"],
        summary="O'quvchining to'liq profili",
        responses={200: StudentProfileSerializer},
    )
    def get(self, request: Request, student_id: UUID) -> Response:
        actor = get_actor(request)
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
        actor = get_actor(request)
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
        actor = get_actor(request)
        if actor.role != UserRole.STUDENT:
            raise PermissionDenied("Faqat o'quvchilar uchun.")
        student = getattr(actor, "student_profile", None)
        if student is None:
            raise PermissionDenied("O'quvchi profili biriktirilmagan.")
        profile = get_student_profile(actor=actor, student_id=student.id)
        return Response(StudentProfileSerializer(profile).data)
