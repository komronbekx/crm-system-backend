from django.contrib import admin

from apps.academics.models import Course, Enrollment, Group, Student


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "price", "branch", "center", "created_at")
    list_filter = ("center", "branch")
    search_fields = ("title", "description")
    list_select_related = ("center", "branch")
    readonly_fields = ("id", "created_at")
    ordering = ("-created_at",)


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "teacher", "branch", "center", "created_at")
    list_filter = ("center", "branch", "course")
    search_fields = ("title", "course__title", "teacher__full_name")
    list_select_related = ("course", "teacher", "branch", "center")
    readonly_fields = ("id", "created_at")
    ordering = ("-created_at",)


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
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
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "group",
        "status",
        "discount",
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
