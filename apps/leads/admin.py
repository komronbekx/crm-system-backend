from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.leads.models import Lead


@admin.register(Lead)
class LeadAdmin(ModelAdmin):
    list_display = (
        "full_name",
        "phone_number",
        "display_status",
        "source",
        "branch",
        "created_at",
    )
    list_filter = ("status", "source", "branch")
    search_fields = ("full_name", "phone_number")
    list_select_related = ("branch",)
    readonly_fields = ("id", "created_at")
    ordering = ("-created_at",)

    @display(
        description="Status",
        ordering="status",
        label={
            "new": "info",
            "contacted": "warning",
            "trial": "info",
            "enrolled": "success",
            "lost": "danger",
        },
    )
    def display_status(self, obj: Lead) -> str:
        return obj.status
