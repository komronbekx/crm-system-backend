from django.urls import path

from apps.leads.views import (
    LeadConvertView,
    LeadDetailView,
    LeadListCreateView,
    PublicLeadApplyView,
    PublicLeadLinkView,
)

urlpatterns = [
    path("", LeadListCreateView.as_view(), name="leads-list-create"),
    path("<uuid:lead_id>/", LeadDetailView.as_view(), name="leads-detail"),
    path("<uuid:lead_id>/convert/", LeadConvertView.as_view(), name="leads-convert"),
    # urlpatterns ichiga:
    path("public-link/", PublicLeadLinkView.as_view(), name="lead-public-link"),
    path(
        "public/<str:api_key>/",
        PublicLeadApplyView.as_view(),
        name="lead-public-apply",
    ),
]
