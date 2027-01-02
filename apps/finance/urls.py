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
from apps.finance.views.payment_export import PaymentExportView
from apps.finance.views.salary import (
    TeacherPayrollCalculateView,
    TeacherPayrollListView,
    TeacherPayrollPayView,
    TeacherSalarySettingListUpsertView,
)
from apps.finance.views.summary import FinanceSummaryView
from apps.notifications.views.telegram_parent import (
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
    path("finance/summary/", FinanceSummaryView.as_view(), name="finance-summary"),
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
    path(
        "finance/salaries/settings/",
        TeacherSalarySettingListUpsertView.as_view(),
        name="salary-settings",
    ),
    path(
        "finance/salaries/",
        TeacherPayrollListView.as_view(),
        name="salary-payrolls",
    ),
    path(
        "finance/salaries/calculate/",
        TeacherPayrollCalculateView.as_view(),
        name="salary-calculate",
    ),
    path(
        "finance/salaries/<uuid:payroll_id>/pay/",
        TeacherPayrollPayView.as_view(),
        name="salary-pay",
    ),
]
