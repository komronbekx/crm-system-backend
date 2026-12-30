from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db.models import QuerySet
from rest_framework.exceptions import NotFound, ValidationError

from apps.finance.models.expense import Expense, ExpenseCategory
from apps.finance.repositories.expense import ExpenseRepository
from apps.finance.services.common import require_center_id
from apps.users.models import CustomUser, UserRole


class ExpenseService:
    def __init__(self, repository: ExpenseRepository) -> None:
        self._repository = repository

    @staticmethod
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

    def list_expenses(
        self,
        *,
        actor: CustomUser,
        raw_branch_id: str | UUID | None = None,
        category: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> QuerySet[Expense]:
        center_id = require_center_id(actor)
        branch_id = self._resolve_branch_id(actor=actor, raw_branch_id=raw_branch_id)
        return self._repository.list_by_center(
            center_id=center_id,
            branch_id=branch_id,
            category=category,
            start_date=start_date,
            end_date=end_date,
        )

    def create_expense(
        self,
        *,
        actor: CustomUser,
        raw_branch_id: str | UUID | None,
        title: str,
        category: str,
        amount: Decimal,
        expense_date: date,
        note: str = "",
    ) -> Expense:
        center_id = require_center_id(actor)
        branch_id = self._resolve_branch_id(actor=actor, raw_branch_id=raw_branch_id)
        branch = None
        if branch_id is not None:
            branch = self._repository.get_branch(
                center_id=center_id, branch_id=branch_id
            )
            if branch is None:
                raise ValidationError({"branch_id": "Filial topilmadi."})
        return self._repository.create_expense(
            center_id=center_id,
            branch=branch,
            title=title.strip(),
            category=category,
            amount=amount,
            expense_date=expense_date,
            note=note.strip(),
            created_by=actor,
        )

    def delete_expense(self, *, actor: CustomUser, expense_id: UUID) -> None:
        center_id = require_center_id(actor)
        expense = self._repository.get_for_delete(
            center_id=center_id,
            expense_id=expense_id,
            branch_id=actor.branch_id,
            restrict_branch=actor.role != UserRole.DIRECTOR,
        )
        if expense is None:
            raise NotFound("Xarajat topilmadi.")
        expense.delete()

    def get_profit_summary(
        self,
        *,
        actor: CustomUser,
        raw_branch_id: str | UUID | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        center_id = require_center_id(actor)
        branch_id = self._resolve_branch_id(actor=actor, raw_branch_id=raw_branch_id)
        zero = Decimal("0.00")
        total_revenue, total_expenses, by_cat_raw = (
            self._repository.get_profit_aggregates(
                center_id=center_id,
                branch_id=branch_id,
                start_date=start_date,
                end_date=end_date,
            )
        )
        net_profit = total_revenue - total_expenses
        margin_pct = (
            round(float(net_profit / total_revenue) * 100, 1)
            if total_revenue > zero
            else 0.0
        )
        return {
            "total_revenue": str(total_revenue),
            "total_expenses": str(total_expenses),
            "net_profit": str(net_profit),
            "margin_pct": margin_pct,
            "expenses_by_category": [
                {
                    "category": cat.value,
                    "label": cat.label,
                    "amount": str(by_cat_raw.get(cat.value, zero)),
                }
                for cat in ExpenseCategory
            ],
        }
