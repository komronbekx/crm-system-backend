from uuid import UUID

from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import GenericAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.containers import get_course_service, get_group_service
from apps.academics.models import Course, Group
from apps.academics.permissions import IsDirectorOrAdminOrReadOnly
from apps.academics.schemas import (
    course_create_schema,
    course_detail_schema,
    course_list_schema,
    course_update_schema,
    group_create_schema,
    group_detail_schema,
    group_list_schema,
    group_update_schema,
)
from apps.academics.serializers import (
    CourseReadSerializer,
    CourseWriteSerializer,
    GroupReadSerializer,
    GroupWriteSerializer,
)
from apps.users.models import CustomUser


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
        queryset = get_course_service().list_courses(actor=actor)
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(CourseReadSerializer(page, many=True).data)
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
        )
        return Response(CourseReadSerializer(course).data)


class GroupListCreateView(GenericAPIView[Group]):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)
    serializer_class = GroupReadSerializer

    @group_list_schema
    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        queryset = get_group_service().list_groups(actor=actor)
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(GroupReadSerializer(page, many=True).data)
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
        )
        return Response(GroupReadSerializer(group).data)
