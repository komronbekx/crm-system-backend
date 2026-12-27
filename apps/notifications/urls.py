from django.urls import path

from apps.notifications.views import (
    NotificationCampaignListView,
    NotificationListView,
    NotificationMarkAllReadView,
    NotificationMarkReadView,
    NotificationSendView,
    NotificationUnreadCountView,
    TelegramSupportWebhookView,
)

urlpatterns = [
    path("", NotificationListView.as_view(), name="notifications-list"),
    path(
        "unread-count/",
        NotificationUnreadCountView.as_view(),
        name="notifications-unread-count",
    ),
    path(
        "read-all/",
        NotificationMarkAllReadView.as_view(),
        name="notifications-read-all",
    ),
    path(
        "send/",
        NotificationSendView.as_view(),
        name="notifications-send",
    ),
    path(
        "sent/",
        NotificationCampaignListView.as_view(),
        name="notifications-sent",
    ),
    path(
        "<uuid:notification_id>/read/",
        NotificationMarkReadView.as_view(),
        name="notifications-mark-read",
    ),
    path(
        "telegram/support/webhook/",
        TelegramSupportWebhookView.as_view(),
        name="telegram-support-webhook",
    ),
]
