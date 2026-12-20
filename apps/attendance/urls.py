from django.urls import path

from apps.attendance.views import (
    LessonAttendanceView,
    LessonBulkGenerateView,
    LessonListCreateView,
)

urlpatterns = [
    path("lessons/", LessonListCreateView.as_view(), name="lessons-list-create"),
    path(
        "lessons/bulk-generate/",
        LessonBulkGenerateView.as_view(),
        name="lessons-bulk-generate",
    ),
    path(
        "lessons/<uuid:lesson_id>/attendance/",
        LessonAttendanceView.as_view(),
        name="lessons-attendance",
    ),
]
