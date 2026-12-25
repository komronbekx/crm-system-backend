from django.contrib import admin
from unfold.admin import ModelAdmin

from apps.ai.models import AIUsageLog


@admin.register(AIUsageLog)
class AIUsageLogAdmin(ModelAdmin):
    list_display = ("center", "user", "request_type", "created_at")
    list_filter = ("request_type", "created_at")
    search_fields = ("center__name", "user__full_name", "user__phone_number")
    readonly_fields = ("id", "center", "user", "request_type", "created_at")
    ordering = ("-created_at",)

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False
