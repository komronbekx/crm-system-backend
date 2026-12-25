from rest_framework import status
from rest_framework.generics import GenericAPIView
from rest_framework.request import Request
from rest_framework.response import Response

from apps.core.limits import ensure_center_limit
from apps.users.containers import get_user_service
from apps.users.models import CustomUser, UserRole
from apps.users.permissions import IsDirectorOrAdmin
from apps.users.schemas import staff_create_schema, staff_list_schema
from apps.users.serializers import (
    StaffCreateSerializer,
    StaffFilterSerializer,
    UserReadSerializer,
)
from apps.users.views.base import get_actor


class StaffListCreateView(GenericAPIView[CustomUser]):
    permission_classes = (IsDirectorOrAdmin,)
    serializer_class = UserReadSerializer

    @staff_list_schema
    def get(self, request: Request) -> Response:
        actor = get_actor(request)
        filter_serializer = StaffFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        branch_id = filter_serializer.validated_data.get("branch_id")

        queryset = get_user_service().list_center_staff(
            actor=actor,
            branch_id=branch_id,
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(
                UserReadSerializer(page, many=True).data,
            )
        return Response(
            UserReadSerializer(queryset, many=True).data,
            status=status.HTTP_200_OK,
        )

    @staff_create_schema
    def post(self, request: Request) -> Response:
        actor = get_actor(request)
        input_serializer = StaffCreateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        if actor.center is not None:
            ensure_center_limit(actor.center, "staff")

        staff = get_user_service().create_staff_member(
            actor=actor,
            full_name=str(data["full_name"]),
            phone_number=str(data["phone_number"]),
            password=str(data["password"]),
            role=UserRole(data["role"]),
            branch_id=data.get("branch_id"),
        )
        return Response(
            UserReadSerializer(staff).data,
            status=status.HTTP_201_CREATED,
        )
