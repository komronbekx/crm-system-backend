from decimal import Decimal
from uuid import UUID

from django.db.models import (
    DecimalField,
    ExpressionWrapper,
    F,
    OuterRef,
    Q,
    QuerySet,
    Subquery,
    Sum,
    Value,
)
from django.db.models.functions import Coalesce

from apps.academics.models import Enrollment
from apps.core.repositories import BaseRepository
from apps.finance.models import Charge, Payment, PaymentStatus


class DebtorRepository(BaseRepository):
    model = Enrollment

    def list_debtors_by_center(
        self,
        *,
        center_id: UUID,
        group_id: UUID | None = None,
        search: str | None = None,
        branch_id: UUID | None = None,
    ) -> QuerySet[Enrollment]:
        money_field = DecimalField(max_digits=12, decimal_places=2)

        charged_subquery = (
            Charge.objects.filter(enrollment_id=OuterRef("pk"))
            .values("enrollment_id")
            .annotate(total=Sum("amount"))
            .values("total")[:1]
        )
        paid_subquery = (
            Payment.objects.filter(
                enrollment_id=OuterRef("pk"),
                status=PaymentStatus.ACTIVE,
            )
            .values("enrollment_id")
            .annotate(total=Sum("amount"))
            .values("total")[:1]
        )

        qs = (
            Enrollment.objects.filter(center_id=center_id)
            .select_related("student", "group", "group__branch")
            .annotate(
                total_charged=Coalesce(
                    Subquery(charged_subquery, output_field=money_field),
                    Value(Decimal("0.00")),
                    output_field=money_field,
                ),
                total_paid=Coalesce(
                    Subquery(paid_subquery, output_field=money_field),
                    Value(Decimal("0.00")),
                    output_field=money_field,
                ),
            )
            .annotate(
                debt=ExpressionWrapper(
                    F("total_charged") - F("total_paid"),
                    output_field=money_field,
                )
            )
            .filter(debt__gt=Decimal("0.00"))
            .order_by("-debt", "-created_at")
        )

        if group_id is not None:
            qs = qs.filter(group_id=group_id)
        if branch_id is not None:
            qs = qs.filter(group__branch_id=branch_id)
        if search:
            qs = qs.filter(
                Q(student__full_name__icontains=search)
                | Q(student__phone_number__icontains=search)
            )
        return qs
