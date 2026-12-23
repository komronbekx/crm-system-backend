from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from unfold.admin import ModelAdmin
from unfold.decorators import display
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from apps.users.models import CustomUser


class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ("full_name", "phone_number", "role", "center")


class CustomUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = CustomUser
        fields = ("full_name", "phone_number", "role", "center", "is_active")


@admin.register(CustomUser)
class CustomUserAdmin(ModelAdmin, BaseUserAdmin):
    form = CustomUserChangeForm
    add_form = CustomUserCreationForm
    change_password_form = AdminPasswordChangeForm

    list_display = (
        "full_name",
        "phone_number",
        "display_role",
        "center",
        "display_is_active",
    )
    list_filter = ("role", "is_active", "center")
    search_fields = ("full_name", "phone_number")
    list_select_related = ("center",)
    ordering = ("full_name",)

    fieldsets = (
        ("Kirish ma'lumotlari", {"fields": ("phone_number", "password")}),
        ("Shaxsiy ma'lumotlar", {"fields": ("full_name",)}),
        ("Markaz va lavozim", {"fields": ("center", "role")}),
        (
            "Ruxsatlar",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "fields": (
                    "phone_number",
                    "full_name",
                    "role",
                    "center",
                    "password1",
                    "password2",
                )
            },
        ),
    )

    @display(
        description="Lavozim",
        ordering="role",
        label={
            "DIRECTOR": "warning",
            "director": "warning",
            "ADMIN": "info",
            "admin": "info",
            "TEACHER": "success",
            "teacher": "success",
            "ACCOUNTANT": "info",
            "accountant": "info",
            "STUDENT": "info",
            "student": "info",
        },
    )
    def display_role(self, obj: CustomUser) -> str:
        return obj.role or "-"

    @display(description="Holat", ordering="is_active", boolean=True)
    def display_is_active(self, obj: CustomUser) -> bool:
        return obj.is_active
