from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from apps.ai.containers import (
    get_ai_usage_limit_service,
    get_dashboard_insights_service,
)
from apps.ai.models import AIRequestType
from apps.ai.serializers import (
    AiDashboardInsightsRequestSerializer,
    AiDashboardInsightsResponseSerializer,
)
from apps.ai.views.base import BaseAiView
from apps.reports.permissions import IsReportViewer


class AiDashboardInsightsView(BaseAiView):
    permission_classes = (IsReportViewer,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "ai"

    @extend_schema(
        tags=["AI"],
        summary="Dashboard ma'lumotlari bo'yicha AI tahlil va tavsiyalar",
        request=AiDashboardInsightsRequestSerializer,
        responses={200: AiDashboardInsightsResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        actor = self.get_actor(request)
        center = self.require_center(actor)
        serializer = AiDashboardInsightsRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        limits = get_ai_usage_limit_service()
        limits.ensure_limit(center)
        summary = get_dashboard_insights_service().generate(
            actor=actor,
            branch_id=data.get("branch_id"),
            lang=data.get("lang", "uz"),
        )
        limits.record_usage(
            center=center,
            user=actor,
            request_type=AIRequestType.DASHBOARD_INSIGHTS,
        )
        return Response({"summary": summary}, status=status.HTTP_200_OK)
