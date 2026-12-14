from django.urls import path

from apps.academics.views import (
    CourseDetailView,
    CourseListCreateView,
    GroupDetailView,
    GroupListCreateView,
)

urlpatterns = [
    path("courses/", CourseListCreateView.as_view(), name="courses-list-create"),
    path("courses/<uuid:course_id>/", CourseDetailView.as_view(), name="courses-detail"),
    path("groups/", GroupListCreateView.as_view(), name="groups-list-create"),
    path("groups/<uuid:group_id>/", GroupDetailView.as_view(), name="groups-detail"),
]
