from django.urls import path

from apps.reports.views import (
    DashboardAnalyticsView,
    DashboardReportView,
    GroupsReportView,
)
from apps.reports.views_search import GlobalSearchView

urlpatterns = [
    path("reports/dashboard/", DashboardReportView.as_view(), name="reports-dashboard"),
    path(
        "reports/dashboard/analytics/",
        DashboardAnalyticsView.as_view(),
        name="reports-dashboard-analytics",
    ),
    path("reports/groups/", GroupsReportView.as_view(), name="reports-groups"),
    path("search/", GlobalSearchView.as_view(), name="global-search"),
]
