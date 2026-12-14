from django.urls import path

from apps.reports.views import DashboardReportView, GroupsReportView

urlpatterns = [
    path("reports/dashboard/", DashboardReportView.as_view(), name="reports-dashboard"),
    path("reports/groups/", GroupsReportView.as_view(), name="reports-groups"),
]
