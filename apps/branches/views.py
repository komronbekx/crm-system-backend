from uuid import UUID

from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import GenericAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.branches.models import Branch
from apps.branches.permissions import IsDirectorOrReadOnly
from apps.branches.repositories import BranchRepository
from apps.branches.schemas import (
    branch_create_schema,
    branch_detail_schema,
    branch_list_schema,
    branch_update_schema,
)
from apps.branches.serializers import (
    BranchCreateSerializer,
    BranchFilterSerializer,
    BranchReadSerializer,
    BranchUpdateSerializer,
)
from apps.branches.services import BranchService
from apps.core.limits import ensure_center_limit
from apps.users.models import CustomUser


def _get_actor(request: Request) -> CustomUser:
    if not isinstance(request.user, CustomUser):
        raise PermissionDenied("Autentifikatsiya talab qilinadi.")
    return request.user


def _get_branch_service() -> BranchService:
    return BranchService(branch_repository=BranchRepository())


class BranchListCreateView(GenericAPIView[Branch]):
    permission_classes = (IsDirectorOrReadOnly,)
    serializer_class = BranchReadSerializer

    @branch_list_schema
    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        filter_serializer = BranchFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        is_active = filter_serializer.validated_data.get("is_active")

        queryset = _get_branch_service().list_branches(
            actor=actor,
            is_active=is_active,
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(
                BranchReadSerializer(page, many=True).data,
            )
        return Response(BranchReadSerializer(queryset, many=True).data)

    @branch_create_schema
    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
        serializer = BranchCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if actor.center is not None:
            ensure_center_limit(actor.center, "branches")

        branch = _get_branch_service().create_branch(
            actor=actor,
            name=data["name"],
            address=data["address"],
            phone_number=data["phone_number"],
        )
        return Response(
            BranchReadSerializer(branch).data,
            status=status.HTTP_201_CREATED,
        )


class BranchDetailUpdateView(APIView):
    permission_classes = (IsDirectorOrReadOnly,)

    @branch_detail_schema
    def get(self, request: Request, branch_id: UUID) -> Response:
        actor = _get_actor(request)
        branch = _get_branch_service().get_branch(actor=actor, branch_id=branch_id)
        return Response(BranchReadSerializer(branch).data, status=status.HTTP_200_OK)

    @branch_update_schema
    def patch(self, request: Request, branch_id: UUID) -> Response:
        actor = _get_actor(request)
        serializer = BranchUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        branch = _get_branch_service().update_branch(
            actor=actor,
            branch_id=branch_id,
            name=data.get("name"),
            address=data.get("address"),
            phone_number=data.get("phone_number"),
            is_active=data.get("is_active"),
        )
        return Response(BranchReadSerializer(branch).data, status=status.HTTP_200_OK)
