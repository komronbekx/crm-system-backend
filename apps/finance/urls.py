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
from apps.finance.views.payment_excel import PaymentExportView
from apps.finance.views.telegram_parent import (
    StudentTelegramLinkView,
    TelegramParentWebhookView,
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
    path(
        "telegram/webhook/",
        TelegramParentWebhookView.as_view(),
        name="telegram-parent-webhook",
    ),
    path(
        "students/<uuid:student_id>/telegram-link/",
        StudentTelegramLinkView.as_view(),
        name="student-telegram-link",
    ),
    path("payments/export/", PaymentExportView.as_view(), name="payments-export"),
]
