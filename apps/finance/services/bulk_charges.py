from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db import transaction

from apps.academics.models import Enrollment, EnrollmentStatus
from apps.academics.services.common import require_center_id
from apps.branches.helpers import resolve_effective_branch_id
from apps.finance.models import Charge
from apps.users.models import CustomUser


@transaction.atomic
def bulk_create_charges(
    *,
    actor: CustomUser,
    for_month: date,
    description: str = "",
    group_id: UUID | None = None,
    branch_id: UUID | None = None,
) -> dict[str, Any]:
    center_id = require_center_id(actor)
    effective_branch_id = resolve_effective_branch_id(
        actor=actor,
        requested_branch_id=branch_id,
    )
    month_start = for_month.replace(day=1)
    default_desc = description.strip() or f"{month_start.strftime('%Y-%m')} oylik to'lov"

    enrollments_qs = (
        Enrollment.objects.filter(
            center_id=center_id,
            status=EnrollmentStatus.ACTIVE,
        )
        .select_related("group__course")
    )
    if effective_branch_id is not None:
        enrollments_qs = enrollments_qs.filter(group__branch_id=effective_branch_id)
    if group_id is not None:
        enrollments_qs = enrollments_qs.filter(group_id=group_id)

    enrollments = list(enrollments_qs)
    if not enrollments:
        return {
            "for_month": month_start,
            "created_count": 0,
            "skipped_count": 0,
        }

    enrollment_ids = [e.id for e in enrollments]
    existing_ids = set(
        Charge.objects.filter(
            center_id=center_id,
            for_month=month_start,
            enrollment_id__in=enrollment_ids,
        ).values_list("enrollment_id", flat=True)
    )

    to_create: list[Charge] = []
    skipped_count = 0

    for enr in enrollments:
        if enr.id in existing_ids:
            skipped_count += 1
            continue
        net_amount = enr.group.course.price - enr.discount
        if net_amount <= Decimal("0.00"):
            skipped_count += 1
            continue
        to_create.append(
            Charge(
                enrollment=enr,
                for_month=month_start,
                amount=net_amount,
                description=default_desc,
                center_id=center_id,
            )
        )

    if to_create:
        Charge.objects.bulk_create(to_create, ignore_conflicts=True)

    return {
        "for_month": month_start,
        "created_count": len(to_create),
        "skipped_count": skipped_count,
    }
