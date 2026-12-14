from drf_spectacular.utils import extend_schema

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

charge_list_schema = extend_schema(
    tags=["Finance"],
    summary="Oylik hisoblar (Charge) ro'yxati",
    parameters=[ChargeFilterSerializer],
    responses={200: ChargeReadSerializer(many=True)},
)

charge_create_schema = extend_schema(
    tags=["Finance"],
    summary="Yangi oylik hisob (Charge) yaratish",
    request=ChargeCreateSerializer,
    responses={201: ChargeReadSerializer},
)

payment_list_schema = extend_schema(
    tags=["Finance"],
    summary="To'lovlar ro'yxati",
    parameters=[PaymentFilterSerializer],
    responses={200: PaymentReadSerializer(many=True)},
)

payment_create_schema = extend_schema(
    tags=["Finance"],
    summary="Yangi to'lov kiritish",
    request=PaymentCreateSerializer,
    responses={201: PaymentReadSerializer},
)

payment_cancel_schema = extend_schema(
    tags=["Finance"],
    summary="To'lovni bekor qilish",
    request=None,
    responses={200: PaymentReadSerializer},
)

debtor_list_schema = extend_schema(
    tags=["Finance"],
    summary="Qarzdorlar ro'yxati",
    parameters=[DebtorFilterSerializer],
    responses={200: DebtorReadSerializer(many=True)},
)
