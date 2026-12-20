from uuid import UUID

from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import GenericAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import Enrollment
from apps.finance.containers import (
    get_charge_service,
    get_debtor_service,
    get_payment_service,
)
from apps.finance.models import Charge, Payment, PaymentStatus, PaymentType
from apps.finance.permissions import IsFinanceStaff
from apps.finance.schemas import (
    charge_create_schema,
    charge_list_schema,
    debtor_list_schema,
    payment_cancel_schema,
    payment_create_schema,
    payment_list_schema,
)
from apps.finance.serializers import (
    ChargeCreateSerializer,
    ChargeFilterSerializer,
    ChargeReadSerializer,
    DebtorFilterSerializer,
    DebtorReadSerializer,
    PaymentCreateSerializer,
    PaymentFilterSerializer,
    PaymentReadSerializer,
)
from apps.users.models import CustomUser
from drf_spectacular.utils import extend_schema

from apps.finance.serializers import (
    BulkChargeCreateSerializer,
    BulkChargeResultSerializer,
)
from apps.finance.services.bulk_charges import bulk_create_charges


def _get_actor(request: Request) -> CustomUser:
    if not isinstance(request.user, CustomUser):
        raise PermissionDenied("Autentifikatsiya talab qilinadi.")
    return request.user


class ChargeListCreateView(GenericAPIView[Charge]):
    permission_classes = (IsFinanceStaff,)
    serializer_class = ChargeReadSerializer

    @charge_list_schema
    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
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
        actor = _get_actor(request)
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


class PaymentListCreateView(GenericAPIView[Payment]):
    permission_classes = (IsFinanceStaff,)
    serializer_class = PaymentReadSerializer

    @payment_list_schema
    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        filter_serializer = PaymentFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        filters = filter_serializer.validated_data

        raw_status = filters.get("status")
        raw_type = filters.get("payment_type")

        queryset = get_payment_service().list_payments(
            actor=actor,
            enrollment_id=filters.get("enrollment_id"),
            status=PaymentStatus(raw_status) if raw_status is not None else None,
            payment_type=PaymentType(raw_type) if raw_type is not None else None,
            branch_id=filters.get("branch_id"),
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(
                PaymentReadSerializer(page, many=True).data,
            )
        return Response(PaymentReadSerializer(queryset, many=True).data)

    @payment_create_schema
    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
        serializer = PaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        payment = get_payment_service().create_payment(
            actor=actor,
            enrollment_id=data["enrollment_id"],
            payment_type=PaymentType(data["payment_type"]),
            amount=data["amount"],
            payment_date=data["payment_date"],
        )
        return Response(
            PaymentReadSerializer(payment).data,
            status=status.HTTP_201_CREATED,
        )


class PaymentCancelView(APIView):
    permission_classes = (IsFinanceStaff,)

    @payment_cancel_schema
    def post(self, request: Request, payment_id: UUID) -> Response:
        actor = _get_actor(request)
        payment = get_payment_service().cancel_payment(
            actor=actor,
            payment_id=payment_id,
        )
        return Response(PaymentReadSerializer(payment).data, status=status.HTTP_200_OK)


class DebtorListView(GenericAPIView[Enrollment]):
    permission_classes = (IsFinanceStaff,)
    serializer_class = DebtorReadSerializer

    @debtor_list_schema
    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        filter_serializer = DebtorFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        filters = filter_serializer.validated_data

        queryset = get_debtor_service().list_debtors(
            actor=actor,
            group_id=filters.get("group_id"),
            search=filters.get("search"),
            branch_id=filters.get("branch_id"),
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(
                DebtorReadSerializer(page, many=True).data,
            )
        return Response(DebtorReadSerializer(queryset, many=True).data)


class ChargeBulkCreateView(APIView):
    permission_classes = (IsFinanceStaff,)

    @extend_schema(
        tags=["Finance"],
        summary="Faol o'quvchilarga ommaviy oylik hisob yaratish",
        request=BulkChargeCreateSerializer,
        responses={201: BulkChargeResultSerializer},
    )
    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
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
