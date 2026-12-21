from django.urls import path

from apps.branches.views import BranchDetailUpdateView, BranchListCreateView

urlpatterns = [
    path("branches/", BranchListCreateView.as_view(), name="branch-list-create"),
    path(
        "branches/<uuid:branch_id>/",
        BranchDetailUpdateView.as_view(),
        name="branch-detail-update",
    ),
]
