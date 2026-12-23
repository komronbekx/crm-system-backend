from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.users.models import Center


@admin.register(Center)
class CenterAdmin(ModelAdmin):
    list_display = ("name", "phone_number", "address", "display_is_active")
    search_fields = ("name", "phone_number")
    list_filter = ("is_active",)
    readonly_fields = ("id",)

    @display(description="Holat", ordering="is_active", boolean=True)
    def display_is_active(self, obj: Center) -> bool:
        return obj.is_active
