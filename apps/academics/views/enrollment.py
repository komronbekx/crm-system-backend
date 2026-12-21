from uuid import UUID

from rest_framework import status
from rest_framework.generics import GenericAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.containers import get_enrollment_service
from apps.academics.models import Enrollment, EnrollmentStatus
from apps.academics.permissions import IsDirectorOrAdminOrReadOnly
from apps.academics.schemas import (
    enrollment_create_schema,
    enrollment_detail_schema,
    enrollment_list_schema,
    enrollment_update_schema,
)
from apps.academics.serializers import (
    EnrollmentCreateSerializer,
    EnrollmentFilterSerializer,
    EnrollmentReadSerializer,
    EnrollmentUpdateSerializer,
)
from apps.academics.views.base import get_actor


class EnrollmentListCreateView(GenericAPIView[Enrollment]):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)
    serializer_class = EnrollmentReadSerializer

    @enrollment_list_schema
    def get(self, request: Request) -> Response:
        actor = get_actor(request)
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
        actor = get_actor(request)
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
        actor = get_actor(request)
        enrollment = get_enrollment_service().get_enrollment(
            actor=actor,
            enrollment_id=enrollment_id,
        )
        return Response(EnrollmentReadSerializer(enrollment).data)

    @enrollment_update_schema
    def patch(self, request: Request, enrollment_id: UUID) -> Response:
        actor = get_actor(request)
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
