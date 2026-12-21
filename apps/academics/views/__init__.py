from .course import CourseDetailView, CourseListCreateView
from .enrollment import EnrollmentDetailView, EnrollmentListCreateView
from .group import GroupDetailInfoView, GroupDetailView, GroupListCreateView
from .student import (
    StudentAccountCreateView,
    StudentDetailView,
    StudentListCreateView,
    StudentMyProfileView,
    StudentProfileView,
)

__all__ = [
    "CourseDetailView",
    "CourseListCreateView",
    "EnrollmentDetailView",
    "EnrollmentListCreateView",
    "GroupDetailInfoView",
    "GroupDetailView",
    "GroupListCreateView",
    "StudentAccountCreateView",
    "StudentDetailView",
    "StudentListCreateView",
    "StudentMyProfileView",
    "StudentProfileView",
]
