from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.notifications.models import Notification


@admin.register(Notification)
class NotificationAdmin(ModelAdmin):
    list_display = (
        "title",
        "user",
        "display_type",
        "display_is_read",
        "center",
        "created_at",
    )
    list_filter = ("notification_type", "is_read", "center")
    search_fields = ("title", "message", "user__full_name", "user__phone_number")
    list_select_related = ("user", "center")
    readonly_fields = ("id", "created_at")
    ordering = ("-created_at",)

    @display(
        description="Turi",
        ordering="notification_type",
        label={
            "lead": "info",
            "payment": "success",
            "enrollment": "info",
            "debt": "danger",
            "system": "warning",
        },
    )
    def display_type(self, obj: Notification) -> str:
        return obj.notification_type

    @display(description="O'qilgan", ordering="is_read", boolean=True)
    def display_is_read(self, obj: Notification) -> bool:
        return obj.is_read
