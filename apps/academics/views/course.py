from uuid import UUID

from rest_framework import status
from rest_framework.generics import GenericAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.containers import get_course_service
from apps.academics.models import Course
from apps.academics.permissions import IsDirectorOrAdminOrReadOnly
from apps.academics.schemas import (
    course_create_schema,
    course_detail_schema,
    course_list_schema,
    course_update_schema,
)
from apps.academics.serializers import (
    CourseFilterSerializer,
    CourseReadSerializer,
    CourseWriteSerializer,
)
from apps.academics.views.base import get_actor


class CourseListCreateView(GenericAPIView[Course]):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)
    serializer_class = CourseReadSerializer

    @course_list_schema
    def get(self, request: Request) -> Response:
        actor = get_actor(request)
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
        actor = get_actor(request)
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
        actor = get_actor(request)
        course = get_course_service().get_course(actor=actor, course_id=course_id)
        return Response(CourseReadSerializer(course).data)

    @course_update_schema
    def patch(self, request: Request, course_id: UUID) -> Response:
        actor = get_actor(request)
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
