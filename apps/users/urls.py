from django.urls import path

from apps.users.views import LoginView, MeView, RefreshView, StaffListCreateView

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("users/me/", MeView.as_view(), name="users-me"),
    path("users/staff/", StaffListCreateView.as_view(), name="users-staff"),
]
