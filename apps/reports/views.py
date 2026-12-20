from dataclasses import asdict

from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.reports.analytics_serializers import (
    DashboardAnalyticsFilterSerializer,
    DashboardAnalyticsSerializer,
)
from apps.reports.containers import get_report_service
from apps.reports.permissions import IsReportViewer
from apps.reports.schemas import dashboard_report_schema, groups_report_schema
from apps.reports.serializers import (
    DashboardFilterSerializer,
    DashboardReportSerializer,
    GroupReportFilterSerializer,
    GroupReportSerializer,
)
from apps.reports.services.analytics import get_dashboard_analytics
from apps.users.models import CustomUser


def _get_actor(request: Request) -> CustomUser:
    if not isinstance(request.user, CustomUser):
        raise PermissionDenied("Autentifikatsiya talab qilinadi.")
    return request.user


class DashboardReportView(APIView):
    permission_classes = (IsReportViewer,)

    @dashboard_report_schema
    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        filter_serializer = DashboardFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        filters = filter_serializer.validated_data

        data = get_report_service().get_dashboard(
            actor=actor,
            start_date=filters.get("start_date"),
            end_date=filters.get("end_date"),
            branch_id=filters.get("branch_id"),
        )
        return Response(
            DashboardReportSerializer(asdict(data)).data,
            status=status.HTTP_200_OK,
        )


class GroupsReportView(APIView):
    permission_classes = (IsReportViewer,)

    @groups_report_schema
    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        filter_serializer = GroupReportFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        filters = filter_serializer.validated_data

        rows = get_report_service().get_groups_report(
            actor=actor,
            branch_id=filters.get("branch_id"),
        )
        return Response(
            GroupReportSerializer([asdict(row) for row in rows], many=True).data,
            status=status.HTTP_200_OK,
        )


class DashboardAnalyticsView(APIView):
    permission_classes = (IsReportViewer,)

    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        filter_serializer = DashboardAnalyticsFilterSerializer(
            data=request.query_params
        )
        filter_serializer.is_valid(raise_exception=True)
        filters = filter_serializer.validated_data

        data = get_dashboard_analytics(
            actor=actor,
            branch_id=filters.get("branch_id"),
        )
        return Response(
            DashboardAnalyticsSerializer(data).data,
            status=status.HTTP_200_OK,
        )
