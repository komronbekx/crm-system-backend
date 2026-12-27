from django.contrib import admin

from apps.gamification.models import PointTransaction


@admin.register(PointTransaction)
class PointTransactionAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "group",
        "points",
        "reason",
        "awarded_by",
        "created_at",
    )
    list_filter = ("reason", "center", "created_at")
    search_fields = ("student__full_name", "note")
    raw_id_fields = ("student", "group", "awarded_by")
