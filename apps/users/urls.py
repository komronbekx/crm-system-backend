from django.urls import path

from apps.users.views import LoginView, MeView, RefreshView, StaffListCreateView
from apps.users.views_settings import (
    CenterSettingsView,
    ChangePasswordView,
    MeUpdateView,
)

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("users/me/", MeView.as_view(), name="users-me"),
    path("users/me/update/", MeUpdateView.as_view(), name="users-me-update"),
    path(
        "users/me/change-password/",
        ChangePasswordView.as_view(),
        name="users-me-change-password",
    ),
    path("users/staff/", StaffListCreateView.as_view(), name="users-staff"),
    path("center/settings/", CenterSettingsView.as_view(), name="center-settings"),
]
