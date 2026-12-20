from django.urls import path

from apps.academics.views import (
    CourseDetailView,
    CourseListCreateView,
    EnrollmentDetailView,
    EnrollmentListCreateView,
    GroupDetailView,
    GroupListCreateView,
    StudentDetailView,
    StudentListCreateView, StudentProfileView,
)

urlpatterns = [
    path("courses/", CourseListCreateView.as_view(), name="courses-list-create"),
    path(
        "courses/<uuid:course_id>/",
        CourseDetailView.as_view(),
        name="courses-detail",
    ),
    path("groups/", GroupListCreateView.as_view(), name="groups-list-create"),
    path("groups/<uuid:group_id>/", GroupDetailView.as_view(), name="groups-detail"),
    path("students/", StudentListCreateView.as_view(), name="students-list-create"),
    path(
        "students/<uuid:student_id>/",
        StudentDetailView.as_view(),
        name="students-detail",
    ),
    path(
        "enrollments/",
        EnrollmentListCreateView.as_view(),
        name="enrollments-list-create",
    ),
    path(
        "enrollments/<uuid:enrollment_id>/",
        EnrollmentDetailView.as_view(),
        name="enrollments-detail",
    ),
    path(
        "students/<uuid:student_id>/profile/",
        StudentProfileView.as_view(),
        name="student-profile",
    ),

]
