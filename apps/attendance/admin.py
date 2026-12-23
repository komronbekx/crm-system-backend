from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.attendance.models import Attendance, Lesson


@admin.register(Lesson)
class LessonAdmin(ModelAdmin):
    list_display = (
        "group",
        "lesson_date",
        "start_time",
        "end_time",
        "center",
        "created_at",
    )
    list_filter = ("center", "group__branch", "lesson_date")
    search_fields = ("group__title",)
    list_select_related = ("group", "group__branch", "center")
    readonly_fields = ("id", "created_at")
    ordering = ("-lesson_date", "-start_time")


@admin.register(Attendance)
class AttendanceAdmin(ModelAdmin):
    list_display = ("student", "lesson", "display_status", "center", "created_at")
    list_filter = ("status", "center", "lesson__lesson_date")
    search_fields = (
        "student__full_name",
        "student__phone_number",
        "lesson__group__title",
    )
    list_select_related = ("student", "lesson", "lesson__group", "center")
    readonly_fields = ("id", "created_at")
    ordering = ("-lesson__lesson_date", "student__full_name")

    @display(
        description="Status",
        ordering="status",
        label={
            "present": "success",
            "absent_excused": "warning",
            "absent_unexcused": "danger",
        },
    )
    def display_status(self, obj: Attendance) -> str:
        return obj.status
