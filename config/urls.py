from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from apps.core.views import DemoLoginView, DemoRequestView
from apps.leads.views import PublicLeadCreateView, RegenerateLeadApiKeyView

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "api/v1/public/demo-requests/",
        DemoRequestView.as_view(),
        name="demo-request",
    ),
    path(
        "api/v1/public/demo-login/",
        DemoLoginView.as_view(),
        name="demo-login",
    ),
    path(
        "api/v1/public/leads/",
        PublicLeadCreateView.as_view(),
        name="public-lead-create",
    ),
    path(
        "api/v1/center/settings/regenerate-lead-key/",
        RegenerateLeadApiKeyView.as_view(),
        name="regenerate-lead-api-key",
    ),
    path("api/v1/", include("apps.core.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path(
        "api/schema/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
]
