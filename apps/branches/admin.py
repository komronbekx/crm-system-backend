from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.branches.models import Branch


@admin.register(Branch)
class BranchAdmin(ModelAdmin):
    list_display = (
        "name",
        "center_id",
        "phone_number",
        "display_is_active",
        "created_at",
    )
    list_filter = ("is_active",)
    search_fields = ("name", "address", "phone_number")
    readonly_fields = ("id", "created_at")
    ordering = ("-created_at",)

    @display(description="Holat", ordering="is_active", boolean=True)
    def display_is_active(self, obj: Branch) -> bool:
        return obj.is_active
