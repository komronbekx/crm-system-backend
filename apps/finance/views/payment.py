from uuid import UUID

from rest_framework import status
from rest_framework.generics import GenericAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.finance.containers import get_payment_service
from apps.finance.models import Payment, PaymentStatus, PaymentType
from apps.finance.permissions import IsFinanceStaff
from apps.finance.schemas import (
    payment_cancel_schema,
    payment_create_schema,
    payment_list_schema,
)
from apps.finance.serializers import (
    PaymentCreateSerializer,
    PaymentFilterSerializer,
    PaymentReadSerializer,
)
from apps.finance.views.base import get_actor


class PaymentListCreateView(GenericAPIView[Payment]):
    permission_classes = (IsFinanceStaff,)
    serializer_class = PaymentReadSerializer

    @payment_list_schema
    def get(self, request: Request) -> Response:
        actor = get_actor(request)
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
        actor = get_actor(request)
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
        actor = get_actor(request)
        payment = get_payment_service().cancel_payment(
            actor=actor,
            payment_id=payment_id,
        )
        return Response(PaymentReadSerializer(payment).data, status=status.HTTP_200_OK)
