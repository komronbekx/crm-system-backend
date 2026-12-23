from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.academics.models import Course, Enrollment, Group, Student


@admin.register(Course)
class CourseAdmin(ModelAdmin):
    list_display = ("title", "display_price", "branch", "center", "created_at")
    list_filter = ("center", "branch")
    search_fields = ("title", "description")
    list_select_related = ("center", "branch")
    readonly_fields = ("id", "created_at")
    ordering = ("-created_at",)

    @display(description="Narxi", ordering="price")
    def display_price(self, obj: Course) -> str:
        return f"{obj.price:,.0f} so'm".replace(",", " ")


@admin.register(Group)
class GroupAdmin(ModelAdmin):
    list_display = ("title", "course", "teacher", "branch", "center", "created_at")
    list_filter = ("center", "branch", "course")
    search_fields = ("title", "course__title", "teacher__full_name")
    list_select_related = ("course", "teacher", "branch", "center")
    readonly_fields = ("id", "created_at")
    ordering = ("-created_at",)


@admin.register(Student)
class StudentAdmin(ModelAdmin):
    list_display = (
        "full_name",
        "phone_number",
        "branch",
        "user",
        "center",
        "created_at",
    )
    list_filter = ("center", "branch")
    search_fields = ("full_name", "phone_number")
    list_select_related = ("branch", "user", "center")
    readonly_fields = ("id", "created_at")
    ordering = ("-created_at",)


@admin.register(Enrollment)
class EnrollmentAdmin(ModelAdmin):
    list_display = (
        "student",
        "group",
        "display_status",
        "display_discount",
        "start_date",
        "end_date",
        "center",
        "created_at",
    )
    list_filter = ("status", "center", "group__branch")
    search_fields = (
        "student__full_name",
        "student__phone_number",
        "group__title",
    )
    list_select_related = ("student", "group", "group__branch", "center")
    readonly_fields = ("id", "created_at")
    ordering = ("-created_at",)

    @display(
        description="Status",
        ordering="status",
        label={
            "active": "success",
            "frozen": "warning",
            "left": "danger",
        },
    )
    def display_status(self, obj: Enrollment) -> str:
        return obj.status

    @display(description="Chegirma", ordering="discount")
    def display_discount(self, obj: Enrollment) -> str:
        if obj.discount and obj.discount > 0:
            return f"{obj.discount:,.0f} so'm".replace(",", " ")
        return "—"
