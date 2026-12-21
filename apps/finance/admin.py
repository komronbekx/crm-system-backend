from django.contrib import admin

from apps.finance.models import Charge, Expense, Payment


@admin.register(Charge)
class ChargeAdmin(admin.ModelAdmin):
    list_display = ("enrollment", "for_month", "amount", "center", "created_at")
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


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "enrollment",
        "amount",
        "payment_type",
        "status",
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


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "amount",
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
