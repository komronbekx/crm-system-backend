from decimal import Decimal
from uuid import UUID

from django.db.models import Sum
from django.db.models.functions import Coalesce
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.branches.models import Branch
from apps.finance.models import Payment, PaymentStatus
from apps.finance.models.expense import Expense, ExpenseCategory
from apps.finance.permissions import IsFinanceStaff
from apps.finance.serializers.expense import (
    ExpenseCreateSerializer,
    ExpenseReadSerializer,
)
from apps.users.models import CustomUser, UserRole


def _get_actor(request: Request) -> CustomUser:
    if not isinstance(request.user, CustomUser):
        raise PermissionDenied("Autentifikatsiya talab qilinadi.")
    return request.user


def _resolve_branch_id(
    *, actor: CustomUser, raw_branch_id: str | UUID | None
) -> UUID | None:
    if actor.role != UserRole.DIRECTOR:
        return actor.branch_id
    if not raw_branch_id:
        return None
    if isinstance(raw_branch_id, UUID):
        return raw_branch_id
    try:
        return UUID(raw_branch_id)
    except ValueError:
        return None


class ExpenseListCreateView(APIView):
    permission_classes = (IsFinanceStaff,)

    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        branch_id = _resolve_branch_id(
            actor=actor,
            raw_branch_id=request.query_params.get("branch_id"),
        )
        qs = Expense.objects.filter(center=actor.center).select_related(
            "branch", "created_by"
        )
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)

        category = request.query_params.get("category")
        if category:
            qs = qs.filter(category=category)

        start_date = request.query_params.get("start_date")
        if start_date:
            qs = qs.filter(expense_date__gte=start_date)

        end_date = request.query_params.get("end_date")
        if end_date:
            qs = qs.filter(expense_date__lte=end_date)

        return Response(
            ExpenseReadSerializer(qs[:200], many=True).data,
            status=status.HTTP_200_OK,
        )

    def post(self, request: Request) -> Response:
        actor = _get_actor(request)
        if actor.center is None or actor.center_id is None:
            raise PermissionDenied("Foydalanuvchi markazga biriktirilmagan.")

        serializer = ExpenseCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        branch_id = _resolve_branch_id(
            actor=actor,
            raw_branch_id=data.get("branch_id"),
        )
        branch: Branch | None = None
        if branch_id is not None:
            branch = Branch.objects.filter(
                id=branch_id, center_id=actor.center_id
            ).first()
            if branch is None:
                raise ValidationError({"branch_id": "Filial topilmadi."})

        expense = Expense.objects.create(
            center=actor.center,
            branch=branch,
            title=data["title"].strip(),
            category=data["category"],
            amount=data["amount"],
            expense_date=data["expense_date"],
            note=data.get("note", "").strip(),
            created_by=actor,
        )
        return Response(
            ExpenseReadSerializer(expense).data,
            status=status.HTTP_201_CREATED,
        )


class ExpenseDeleteView(APIView):
    permission_classes = (IsFinanceStaff,)

    def delete(self, request: Request, expense_id: UUID) -> Response:
        actor = _get_actor(request)
        qs = Expense.objects.filter(id=expense_id, center=actor.center)
        if actor.role != UserRole.DIRECTOR:
            if actor.branch_id is None:
                raise NotFound("Xarajat topilmadi.")
            qs = qs.filter(branch_id=actor.branch_id)
        expense = qs.first()
        if expense is None:
            raise NotFound("Xarajat topilmadi.")
        expense.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProfitSummaryView(APIView):
    permission_classes = (IsFinanceStaff,)

    def get(self, request: Request) -> Response:
        actor = _get_actor(request)
        branch_id = _resolve_branch_id(
            actor=actor,
            raw_branch_id=request.query_params.get("branch_id"),
        )
        start_date = request.query_params.get("start_date")
        end_date = request.query_params.get("end_date")
        zero = Decimal("0.00")

        payments_qs = Payment.objects.filter(
            center=actor.center,
            status=PaymentStatus.ACTIVE,
        )
        expenses_qs = Expense.objects.filter(center=actor.center)

        if branch_id is not None:
            payments_qs = payments_qs.filter(enrollment__group__branch_id=branch_id)
            expenses_qs = expenses_qs.filter(branch_id=branch_id)
        if start_date:
            payments_qs = payments_qs.filter(payment_date__gte=start_date)
            expenses_qs = expenses_qs.filter(expense_date__gte=start_date)
        if end_date:
            payments_qs = payments_qs.filter(payment_date__lte=end_date)
            expenses_qs = expenses_qs.filter(expense_date__lte=end_date)

        total_revenue: Decimal = payments_qs.aggregate(
            total=Coalesce(Sum("amount"), zero)
        )["total"]
        total_expenses: Decimal = expenses_qs.aggregate(
            total=Coalesce(Sum("amount"), zero)
        )["total"]
        net_profit = total_revenue - total_expenses
        margin_pct = (
            round(float(net_profit / total_revenue) * 100, 1)
            if total_revenue > zero
            else 0.0
        )

        by_cat_raw = {
            row["category"]: row["total"]
            for row in expenses_qs.values("category").annotate(
                total=Coalesce(Sum("amount"), zero)
            )
        }
        expenses_by_category = [
            {
                "category": cat.value,
                "label": cat.label,
                "amount": str(by_cat_raw.get(cat.value, zero)),
            }
            for cat in ExpenseCategory
        ]

        return Response(
            {
                "total_revenue": str(total_revenue),
                "total_expenses": str(total_expenses),
                "net_profit": str(net_profit),
                "margin_pct": margin_pct,
                "expenses_by_category": expenses_by_category,
            },
            status=status.HTTP_200_OK,
        )
