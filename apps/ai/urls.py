from django.urls import path

from apps.ai.views import (
    AiChatView,
    AiDashboardInsightsView,
    AiGenerateMessageView,
)

urlpatterns = [
    path("chat/", AiChatView.as_view(), name="ai-chat"),
    path(
        "dashboard-insights/",
        AiDashboardInsightsView.as_view(),
        name="ai-dashboard-insights",
    ),
    path(
        "generate-message/",
        AiGenerateMessageView.as_view(),
        name="ai-generate-message",
    ),
]
