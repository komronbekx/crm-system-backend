from django.contrib import admin

from apps.branches.models import Branch


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):  # noqa: type-arg
    list_display = ("name", "center_id", "phone_number", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "address", "phone_number")
