from django.urls import include, path

from .views import HealthResponseView

urlpatterns = [
    path("health/", HealthResponseView.as_view(), name="health"),
    path("", include("apps.users.urls")),
    path("", include("apps.academics.urls")),
    path("", include("apps.finance.urls")),
    path("", include("apps.attendance.urls")),
    path("", include("apps.reports.urls")),
    path("", include("apps.branches.urls")),
    path("leads/", include("apps.leads.urls")),
    path("ai/", include("apps.ai.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("gamification/", include("apps.gamification.urls")),
]
