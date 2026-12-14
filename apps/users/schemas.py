from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)

from apps.users.serializers import StaffCreateSerializer, UserReadSerializer

login_schema = extend_schema(
    tags=["Auth"],
    summary="Tizimga kirish (JWT token olish)",
    request=TokenObtainPairSerializer,
    responses={
        200: TokenObtainPairSerializer,
        401: OpenApiResponse(description="Telefon raqami yoki parol noto'g'ri"),
        429: OpenApiResponse(description="Urinishlar soni oshib ketdi"),
    },
)

refresh_schema = extend_schema(
    tags=["Auth"],
    summary="Access tokenni yangilash",
    request=TokenRefreshSerializer,
    responses={200: TokenRefreshSerializer},
)

me_schema = extend_schema(
    tags=["Users"],
    summary="Joriy foydalanuvchi profili",
    responses={200: UserReadSerializer},
)

staff_list_schema = extend_schema(
    tags=["Users"],
    summary="Markaz xodimlari ro'yxati",
    responses={200: UserReadSerializer(many=True)},
)

staff_create_schema = extend_schema(
    tags=["Users"],
    summary="Markazga yangi xodim qo'shish",
    request=StaffCreateSerializer,
    responses={201: UserReadSerializer},
)
