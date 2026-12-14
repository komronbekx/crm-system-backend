from django.urls import path

from apps.finance.views import (
    ChargeListCreateView,
    DebtorListView,
    PaymentCancelView,
    PaymentListCreateView,
)

urlpatterns = [
    path("charges/", ChargeListCreateView.as_view(), name="charges-list-create"),
    path("payments/", PaymentListCreateView.as_view(), name="payments-list-create"),
    path("payments/<uuid:payment_id>/cancel/", PaymentCancelView.as_view(), name="payments-cancel"),
    path("debtors/", DebtorListView.as_view(), name="debtors-list"),
]
