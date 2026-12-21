from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import GenericAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.finance.containers import get_charge_service
from apps.finance.models import Charge
from apps.finance.permissions import IsFinanceStaff
from apps.finance.schemas import charge_create_schema, charge_list_schema
from apps.finance.serializers import (
    BulkChargeCreateSerializer,
    BulkChargeResultSerializer,
    ChargeCreateSerializer,
    ChargeFilterSerializer,
    ChargeReadSerializer,
)
from apps.finance.services.bulk_charges import bulk_create_charges
from apps.finance.views.base import get_actor


class ChargeListCreateView(GenericAPIView[Charge]):
    permission_classes = (IsFinanceStaff,)
    serializer_class = ChargeReadSerializer

    @charge_list_schema
    def get(self, request: Request) -> Response:
        actor = get_actor(request)
        filter_serializer = ChargeFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        filters = filter_serializer.validated_data

        queryset = get_charge_service().list_charges(
            actor=actor,
            enrollment_id=filters.get("enrollment_id"),
            for_month=filters.get("for_month"),
            branch_id=filters.get("branch_id"),
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(
                ChargeReadSerializer(page, many=True).data,
            )
        return Response(ChargeReadSerializer(queryset, many=True).data)

    @charge_create_schema
    def post(self, request: Request) -> Response:
        actor = get_actor(request)
        serializer = ChargeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        charge = get_charge_service().create_charge(
            actor=actor,
            enrollment_id=data["enrollment_id"],
            for_month=data["for_month"],
            amount=data["amount"],
            description=data["description"],
        )
        return Response(
            ChargeReadSerializer(charge).data,
            status=status.HTTP_201_CREATED,
        )


class ChargeBulkCreateView(APIView):
    permission_classes = (IsFinanceStaff,)

    @extend_schema(
        tags=["Finance"],
        summary="Faol o'quvchilarga ommaviy oylik hisob yaratish",
        request=BulkChargeCreateSerializer,
        responses={201: BulkChargeResultSerializer},
    )
    def post(self, request: Request) -> Response:
        actor = get_actor(request)
        serializer = BulkChargeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        result = bulk_create_charges(
            actor=actor,
            for_month=data["for_month"],
            description=data["description"],
            group_id=data.get("group_id"),
            branch_id=data.get("branch_id"),
        )
        return Response(
            BulkChargeResultSerializer(result).data,
            status=status.HTTP_201_CREATED,
        )
