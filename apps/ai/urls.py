from django.urls import path

from apps.ai.views import (
    AiChatView,
    AiDashboardInsightsView,
    AiGenerateMessageView,
    AiParentReportPreviewView,
    AiParentReportSendView,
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
    path(
        "parent-report/",
        AiParentReportPreviewView.as_view(),
        name="ai-parent-report",
    ),
    path(
        "parent-report/send/",
        AiParentReportSendView.as_view(),
        name="ai-parent-report-send",
    ),
]
