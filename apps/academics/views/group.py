from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import GenericAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.containers import get_group_service
from apps.academics.models import Group
from apps.academics.permissions import IsDirectorOrAdminOrReadOnly
from apps.academics.schemas import (
    group_create_schema,
    group_detail_schema,
    group_list_schema,
    group_update_schema,
)
from apps.academics.serializers import (
    GroupFilterSerializer,
    GroupReadSerializer,
    GroupWriteSerializer,
)
from apps.academics.serializers.group_detail import GroupDetailSerializer
from apps.academics.services.group_detail import get_group_detail
from apps.academics.views.base import get_actor


class GroupListCreateView(GenericAPIView[Group]):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)
    serializer_class = GroupReadSerializer

    @group_list_schema
    def get(self, request: Request) -> Response:
        actor = get_actor(request)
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
        actor = get_actor(request)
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
        actor = get_actor(request)
        group = get_group_service().get_group(actor=actor, group_id=group_id)
        return Response(GroupReadSerializer(group).data)

    @group_update_schema
    def patch(self, request: Request, group_id: UUID) -> Response:
        actor = get_actor(request)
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


class GroupDetailInfoView(APIView):
    permission_classes = (IsDirectorOrAdminOrReadOnly,)

    @extend_schema(
        tags=["Academics"],
        summary="Guruhning ichki sahifa ma'lumotlari",
        responses={200: GroupDetailSerializer},
    )
    def get(self, request: Request, group_id: UUID) -> Response:
        actor = get_actor(request)
        data = get_group_detail(actor=actor, group_id=group_id)
        return Response(GroupDetailSerializer(data).data)
