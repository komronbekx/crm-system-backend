from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db.models import QuerySet, Sum
from django.db.models.functions import Coalesce

from apps.branches.models import Branch
from apps.core.repositories import BaseRepository
from apps.finance.models import Payment, PaymentStatus
from apps.finance.models.expense import Expense
from apps.users.models import CustomUser


class ExpenseRepository(BaseRepository):
    model = Expense

    def list_by_center(
        self,
        *,
        center_id: UUID,
        branch_id: UUID | None = None,
        category: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        limit: int = 200,
    ) -> QuerySet[Expense]:
        qs = Expense.objects.filter(center_id=center_id).select_related(
            "branch", "created_by"
        )
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        if category:
            qs = qs.filter(category=category)
        if start_date:
            qs = qs.filter(expense_date__gte=start_date)
        if end_date:
            qs = qs.filter(expense_date__lte=end_date)
        return qs[:limit]

    def get_branch(self, *, center_id: UUID, branch_id: UUID) -> Branch | None:
        return Branch.objects.filter(id=branch_id, center_id=center_id).first()

    def create_expense(
        self,
        *,
        center_id: UUID,
        branch: Branch | None,
        title: str,
        category: str,
        amount: Decimal,
        expense_date: date,
        note: str,
        created_by: CustomUser,
    ) -> Expense:
        return Expense.objects.create(
            center_id=center_id,
            branch=branch,
            title=title,
            category=category,
            amount=amount,
            expense_date=expense_date,
            note=note,
            created_by=created_by,
        )

    def get_for_delete(
        self,
        *,
        center_id: UUID,
        expense_id: UUID,
        branch_id: UUID | None = None,
        restrict_branch: bool = False,
    ) -> Expense | None:
        qs = Expense.objects.filter(id=expense_id, center_id=center_id)
        if restrict_branch:
            if branch_id is None:
                return None
            qs = qs.filter(branch_id=branch_id)
        return qs.first()

    def get_profit_aggregates(
        self,
        *,
        center_id: UUID,
        branch_id: UUID | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> tuple[Decimal, Decimal, dict[str, Decimal]]:
        zero = Decimal("0.00")
        payments_qs = Payment.objects.filter(
            center_id=center_id, status=PaymentStatus.ACTIVE
        )
        expenses_qs = Expense.objects.filter(center_id=center_id)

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
        by_category: dict[str, Decimal] = {
            row["category"]: row["total"]
            for row in expenses_qs.values("category").annotate(
                total=Coalesce(Sum("amount"), zero)
            )
        }
        return total_revenue, total_expenses, by_category
