from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.finance.containers import get_finance_summary_service
from apps.finance.permissions import IsFinanceStaff
from apps.finance.views.base import get_actor


class FinanceSummaryFilterSerializer(serializers.Serializer[None]):
    branch_id = serializers.UUIDField(required=False)


class FinanceSummaryView(APIView):
    permission_classes = (IsFinanceStaff,)

    @extend_schema(
        tags=["Finance"],
        summary="Moliya bo'yicha umumiy summalar",
        parameters=[OpenApiParameter("branch_id", str, required=False)],
        responses={
            200: inline_serializer(
                name="FinanceSummary",
                fields={
                    "charge_count": serializers.IntegerField(),
                    "total_charged": serializers.CharField(),
                    "payment_count": serializers.IntegerField(),
                    "total_paid": serializers.CharField(),
                    "debtor_count": serializers.IntegerField(),
                    "total_debt": serializers.CharField(),
                },
            )
        },
    )
    def get(self, request: Request) -> Response:
        actor = get_actor(request)
        filters = FinanceSummaryFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)
        return Response(
            get_finance_summary_service().get_summary(
                actor=actor, branch_id=filters.validated_data.get("branch_id")
            )
        )
