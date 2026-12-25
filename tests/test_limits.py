from datetime import date, timedelta
from typing import Any

import pytest
from rest_framework.exceptions import PermissionDenied

from apps.core.limits import ensure_center_limit
from apps.users.models import UserRole
from apps.users.models.center import PlanType

pytestmark = pytest.mark.django_db


def test_start_plan_allows_one_branch_and_blocks_second(
    center_factory: Any,
    branch_factory: Any,
) -> None:
    center = center_factory(plan=PlanType.START)
    ensure_center_limit(center, "branches")

    branch_factory(center=center, name="Filial 1")
    with pytest.raises(PermissionDenied, match="Start"):
        ensure_center_limit(center, "branches")


def test_inactive_branch_does_not_count_toward_limit(
    center_factory: Any,
    branch_factory: Any,
) -> None:
    center = center_factory(plan=PlanType.START)
    branch_factory(center=center, name="Eski filial", is_active=False)
    ensure_center_limit(center, "branches")


def test_pro_plan_allows_three_branches_and_blocks_fourth(
    center_factory: Any,
    branch_factory: Any,
) -> None:
    center = center_factory(plan=PlanType.PRO)
    for idx in range(3):
        ensure_center_limit(center, "branches")
        branch_factory(center=center, name=f"Filial {idx + 1}")

    with pytest.raises(PermissionDenied, match="Pro"):
        ensure_center_limit(center, "branches")


def test_business_plan_has_no_branch_limit(
    center_factory: Any,
    branch_factory: Any,
) -> None:
    center = center_factory(plan=PlanType.BUSINESS)
    for idx in range(5):
        branch_factory(center=center, name=f"Filial {idx + 1}")
    ensure_center_limit(center, "branches")


def test_staff_limit_excludes_students(
    center_factory: Any,
    branch_factory: Any,
    user_factory: Any,
) -> None:
    center = center_factory(plan=PlanType.START)
    branch = branch_factory(center=center)

    for _ in range(4):
        user_factory(center=center, branch=branch, role=UserRole.TEACHER)
    # Students must not consume staff quota
    user_factory(center=center, branch=branch, role=UserRole.STUDENT)
    ensure_center_limit(center, "staff")

    # 5th active staff member hits Start limit
    user_factory(center=center, branch=branch, role=UserRole.ADMIN)
    with pytest.raises(PermissionDenied, match="xodim"):
        ensure_center_limit(center, "staff")


def test_expired_subscription_blocks_creation_except_demo(
    center_factory: Any,
) -> None:
    yesterday = date.today() - timedelta(days=1)
    real_center = center_factory(plan=PlanType.PRO, subscription_ends_at=yesterday)
    with pytest.raises(PermissionDenied, match="tugagan"):
        ensure_center_limit(real_center, "branches")

    demo_center = center_factory(
        plan=PlanType.PRO,
        is_demo=True,
        subscription_ends_at=yesterday,
    )
    ensure_center_limit(demo_center, "branches")
