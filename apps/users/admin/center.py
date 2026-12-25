from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.users.models import Center
from apps.users.models.center import PlanType


@admin.register(Center)
class CenterAdmin(ModelAdmin):
    list_display = (
        "name",
        "display_plan",
        "subscription_ends_at",
        "display_is_demo",
        "display_is_active",
        "phone_number",
    )
    search_fields = ("name", "phone_number")
    list_filter = ("plan", "is_demo", "is_active")
    readonly_fields = ("id", "created_at", "updated_at")
    ordering = ("-created_at",)

    @display(
        description="Tarif",
        ordering="plan",
        label={
            PlanType.TRIAL: "warning",
            PlanType.START: "info",
            PlanType.PRO: "success",
            PlanType.BUSINESS: "success",
        },
    )
    def display_plan(self, obj: Center) -> tuple[str, str]:
        return obj.plan, obj.get_plan_display()

    @display(description="Demo", ordering="is_demo", boolean=True)
    def display_is_demo(self, obj: Center) -> bool:
        return obj.is_demo

    @display(description="Holat", ordering="is_active", boolean=True)
    def display_is_active(self, obj: Center) -> bool:
        return obj.is_active
