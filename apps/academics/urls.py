from django.urls import path

from apps.academics.views import (
    CourseDetailView,
    CourseListCreateView,
    EnrollmentDetailView,
    EnrollmentListCreateView,
    GroupDetailInfoView,
    GroupDetailView,
    GroupListCreateView,
    StudentAccountCreateView,
    StudentDetailView,
    StudentListCreateView,
    StudentMyProfileView,
    StudentProfileView,
)
from apps.academics.views.student_excel import (
    StudentExportView,
    StudentImportTemplateView,
    StudentImportView,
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
    path(
        "students/me/profile/",
        StudentMyProfileView.as_view(),
        name="student-my-profile",
    ),
    path(
        "students/<uuid:student_id>/account/",
        StudentAccountCreateView.as_view(),
        name="student-account-create",
    ),
    path(
        "groups/<uuid:group_id>/detail/",
        GroupDetailInfoView.as_view(),
        name="group-detail-info",
    ),
    path("students/export/", StudentExportView.as_view(), name="students-export"),
    path(
        "students/import/template/",
        StudentImportTemplateView.as_view(),
        name="students-import-template",
    ),
    path("students/import/", StudentImportView.as_view(), name="students-import"),
]
