from uuid import UUID

from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.finance.containers import get_expense_service
from apps.finance.permissions import IsFinanceStaff
from apps.finance.serializers.expense import (
    ExpenseCreateSerializer,
    ExpenseReadSerializer,
)
from apps.finance.views.base import get_actor


class ExpenseListCreateView(APIView):
    permission_classes = (IsFinanceStaff,)

    def get(self, request: Request) -> Response:
        actor = get_actor(request)
        qs = get_expense_service().list_expenses(
            actor=actor,
            raw_branch_id=request.query_params.get("branch_id"),
            category=request.query_params.get("category"),
            start_date=request.query_params.get("start_date"),
            end_date=request.query_params.get("end_date"),
        )
        return Response(
            ExpenseReadSerializer(qs, many=True).data,
            status=status.HTTP_200_OK,
        )

    def post(self, request: Request) -> Response:
        actor = get_actor(request)
        serializer = ExpenseCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        expense = get_expense_service().create_expense(
            actor=actor,
            raw_branch_id=data.get("branch_id"),
            title=data["title"],
            category=data["category"],
            amount=data["amount"],
            expense_date=data["expense_date"],
            note=data.get("note", ""),
        )
        return Response(
            ExpenseReadSerializer(expense).data,
            status=status.HTTP_201_CREATED,
        )


class ExpenseDeleteView(APIView):
    permission_classes = (IsFinanceStaff,)

    def delete(self, request: Request, expense_id: UUID) -> Response:
        actor = get_actor(request)
        get_expense_service().delete_expense(actor=actor, expense_id=expense_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProfitSummaryView(APIView):
    permission_classes = (IsFinanceStaff,)

    def get(self, request: Request) -> Response:
        actor = get_actor(request)
        summary = get_expense_service().get_profit_summary(
            actor=actor,
            raw_branch_id=request.query_params.get("branch_id"),
            start_date=request.query_params.get("start_date"),
            end_date=request.query_params.get("end_date"),
        )
        return Response(summary, status=status.HTTP_200_OK)
