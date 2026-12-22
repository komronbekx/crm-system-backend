from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.finance.models import Charge, Expense, Payment


def _format_uzs(value: object) -> str:
    return f"{float(str(value)):,.0f} so'm".replace(",", " ")


@admin.register(Charge)
class ChargeAdmin(ModelAdmin):
    list_display = ("enrollment", "for_month", "display_amount", "center", "created_at")
    list_filter = ("center", "for_month", "enrollment__group__branch")
    search_fields = (
        "enrollment__student__full_name",
        "enrollment__student__phone_number",
        "enrollment__group__title",
        "description",
    )
    list_select_related = (
        "enrollment",
        "enrollment__student",
        "enrollment__group",
        "center",
    )
    readonly_fields = ("id", "created_at")
    ordering = ("-for_month", "-created_at")

    @display(description="Summa", ordering="amount")
    def display_amount(self, obj: Charge) -> str:
        return _format_uzs(obj.amount)


@admin.register(Payment)
class PaymentAdmin(ModelAdmin):
    list_display = (
        "enrollment",
        "display_amount",
        "display_payment_type",
        "display_status",
        "payment_date",
        "center",
        "created_at",
    )
    list_filter = (
        "status",
        "payment_type",
        "center",
        "payment_date",
        "enrollment__group__branch",
    )
    search_fields = (
        "enrollment__student__full_name",
        "enrollment__student__phone_number",
        "enrollment__group__title",
    )
    list_select_related = (
        "enrollment",
        "enrollment__student",
        "enrollment__group",
        "center",
    )
    readonly_fields = ("id", "created_at")
    ordering = ("-payment_date", "-created_at")

    @display(description="Summa", ordering="amount")
    def display_amount(self, obj: Payment) -> str:
        return _format_uzs(obj.amount)

    @display(
        description="To'lov usuli",
        ordering="payment_type",
        label={
            "cash": "success",
            "card": "info",
        },
    )
    def display_payment_type(self, obj: Payment) -> str:
        return obj.payment_type

    @display(
        description="Holat",
        ordering="status",
        label={
            "active": "success",
            "cancelled": "danger",
        },
    )
    def display_status(self, obj: Payment) -> str:
        return obj.status


@admin.register(Expense)
class ExpenseAdmin(ModelAdmin):
    list_display = (
        "title",
        "display_category",
        "display_amount",
        "expense_date",
        "branch",
        "created_by",
        "center",
        "created_at",
    )
    list_filter = ("category", "center", "branch", "expense_date")
    search_fields = ("title", "note")
    list_select_related = ("branch", "created_by", "center")
    readonly_fields = ("id", "created_at")
    ordering = ("-expense_date", "-created_at")

    @display(
        description="Kategoriya",
        ordering="category",
        label={
            "salary": "info",
            "rent": "warning",
            "marketing": "info",
            "utilities": "warning",
            "other": "info",
        },
    )
    def display_category(self, obj: Expense) -> str:
        return obj.category

    @display(description="Summa", ordering="amount")
    def display_amount(self, obj: Expense) -> str:
        return _format_uzs(obj.amount)
