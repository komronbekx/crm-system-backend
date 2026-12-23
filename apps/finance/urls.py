from django.urls import path

from apps.finance.views import (
    ChargeBulkCreateView,
    ChargeListCreateView,
    DebtorListView,
    PaymentCancelView,
    PaymentListCreateView,
)
from apps.finance.views.expense import (
    ExpenseDeleteView,
    ExpenseListCreateView,
    ProfitSummaryView,
)

urlpatterns = [
    path("charges/", ChargeListCreateView.as_view(), name="charges-list-create"),
    path("charges/bulk/", ChargeBulkCreateView.as_view(), name="charges-bulk-create"),
    path("payments/", PaymentListCreateView.as_view(), name="payments-list-create"),
    path(
        "payments/<uuid:payment_id>/cancel/",
        PaymentCancelView.as_view(),
        name="payments-cancel",
    ),
    path("debtors/", DebtorListView.as_view(), name="debtors-list"),
    path("expenses/", ExpenseListCreateView.as_view(), name="expenses-list-create"),
    path(
        "expenses/<uuid:expense_id>/",
        ExpenseDeleteView.as_view(),
        name="expenses-delete",
    ),
    path("finance/profit/", ProfitSummaryView.as_view(), name="finance-profit"),
]
