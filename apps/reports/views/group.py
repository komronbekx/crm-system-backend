from dataclasses import asdict

from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.reports.containers import get_report_service
from apps.reports.permissions import IsReportViewer
from apps.reports.schemas import groups_report_schema
from apps.reports.serializers import (
    GroupReportFilterSerializer,
    GroupReportSerializer,
)
from apps.reports.views.base import get_actor


class GroupsReportView(APIView):
    permission_classes = (IsReportViewer,)

    @groups_report_schema
    def get(self, request: Request) -> Response:
        actor = get_actor(request)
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
