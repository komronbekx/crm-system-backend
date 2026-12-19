from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.users.containers import get_user_service
from apps.users.models import CustomUser, UserRole
from apps.users.permissions import IsDirectorOrAdmin
from apps.users.schemas import (
    login_schema,
    me_schema,
    refresh_schema,
    staff_create_schema,
    staff_list_schema,
)
from apps.users.serializers import (
    StaffCreateSerializer,
    UserReadSerializer,
    StaffFilterSerializer,
)


class LoginView(TokenObtainPairView):
    permission_classes = (AllowAny,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "login"

    @login_schema
    def post(self, request: Request, *args: object, **kwargs: object) -> Response:
        return super().post(request, *args, **kwargs)


class RefreshView(TokenRefreshView):
    permission_classes = (AllowAny,)

    @refresh_schema
    def post(self, request: Request, *args: object, **kwargs: object) -> Response:
        return super().post(request, *args, **kwargs)


class MeView(APIView):
    permission_classes = (IsAuthenticated,)

    @me_schema
    def get(self, request: Request) -> Response:
        if not isinstance(request.user, CustomUser):
            raise PermissionDenied("Autentifikatsiya talab qilinadi.")
        serializer = UserReadSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)


class StaffListCreateView(GenericAPIView[CustomUser]):
    permission_classes = (IsDirectorOrAdmin,)
    serializer_class = UserReadSerializer

    @staff_list_schema
    def get(self, request: Request) -> Response:
        if not isinstance(request.user, CustomUser):
            raise PermissionDenied("Autentifikatsiya talab qilinadi.")

        filter_serializer = StaffFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        branch_id = filter_serializer.validated_data.get("branch_id")

        service = get_user_service()
        queryset = service.list_center_staff(
            actor=request.user,
            branch_id=branch_id,
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = UserReadSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = UserReadSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @staff_create_schema
    def post(self, request: Request) -> Response:
        if not isinstance(request.user, CustomUser):
            raise PermissionDenied("Autentifikatsiya talab qilinadi.")

        input_serializer = StaffCreateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        service = get_user_service()
        staff = service.create_staff_member(
            actor=request.user,
            full_name=str(data["full_name"]),
            phone_number=str(data["phone_number"]),
            password=str(data["password"]),
            role=UserRole(data["role"]),
            branch_id=data.get("branch_id"),
        )
        output_serializer = UserReadSerializer(staff)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)
