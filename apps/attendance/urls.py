from django.urls import path

from apps.attendance.views import LessonAttendanceView, LessonListCreateView

urlpatterns = [
    path("lessons/", LessonListCreateView.as_view(), name="lessons-list-create"),
    path(
        "lessons/<uuid:lesson_id>/attendance/",
        LessonAttendanceView.as_view(),
        name="lessons-attendance",
    ),
]
