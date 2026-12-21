from django.contrib import admin

from apps.leads.models import Lead


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "phone_number",
        "status",
        "source",
        "branch",
        "created_at",
    )
    list_filter = ("status", "source", "branch")
    search_fields = ("full_name", "phone_number")
