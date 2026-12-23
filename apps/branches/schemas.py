from drf_spectacular.utils import OpenApiParameter, extend_schema

from apps.branches.serializers import (
    BranchCreateSerializer,
    BranchReadSerializer,
    BranchUpdateSerializer,
)

branch_list_schema = extend_schema(
    tags=["Branches"],
    summary="Markaz filiallari ro'yxatini olish",
    parameters=[
        OpenApiParameter(name="is_active", type=bool, required=False),
    ],
    responses={200: BranchReadSerializer(many=True)},
)

branch_create_schema = extend_schema(
    tags=["Branches"],
    summary="Yangi filial yaratish (faqat DIRECTOR)",
    request=BranchCreateSerializer,
    responses={201: BranchReadSerializer},
)

branch_detail_schema = extend_schema(
    tags=["Branches"],
    summary="Filial ma'lumotini olish",
    responses={200: BranchReadSerializer},
)

branch_update_schema = extend_schema(
    tags=["Branches"],
    summary="Filial ma'lumotini yangilash (faqat DIRECTOR)",
    request=BranchUpdateSerializer,
    responses={200: BranchReadSerializer},
)
