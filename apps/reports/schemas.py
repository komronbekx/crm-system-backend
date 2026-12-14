from drf_spectacular.utils import extend_schema

from apps.reports.serializers import (
    DashboardFilterSerializer,
    DashboardReportSerializer,
    GroupReportSerializer,
)

dashboard_report_schema = extend_schema(
    tags=["Reports"],
    summary="Markazning umumiy ko'rsatkichlari (Dashboard)",
    parameters=[DashboardFilterSerializer],
    responses={200: DashboardReportSerializer},
)

groups_report_schema = extend_schema(
    tags=["Reports"],
    summary="Guruhlar kesimida hisobot",
    responses={200: GroupReportSerializer(many=True)},
)
