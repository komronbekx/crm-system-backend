from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from rest_framework.test import APIClient

from apps.academics.models import Enrollment
from apps.finance.models import Charge, Payment, PaymentStatus
from apps.notifications.models import Notification, NotificationType
from apps.notifications.tasks import send_daily_debt_reminders
from apps.users.models import UserRole

pytestmark = pytest.mark.django_db


def test_health_endpoint_is_public(api_client: APIClient) -> None:
    response = api_client.get("/api/v1/health/")
    assert response.status_code == 200


def test_dashboard_requires_authentication(api_client: APIClient) -> None:
    response = api_client.get("/api/v1/reports/dashboard/")
    assert response.status_code == 401


def test_dashboard_forbids_student_role(
    auth_client: Any,
    center_factory: Any,
    branch_factory: Any,
    user_factory: Any,
) -> None:
    center = center_factory()
    branch = branch_factory(center=center)
    student_user = user_factory(center=center, branch=branch, role=UserRole.STUDENT)

    client = auth_client(student_user)
    response = client.get("/api/v1/reports/dashboard/")
    assert response.status_code == 403


def test_dashboard_and_groups_allow_director(
    auth_client: Any,
    center_factory: Any,
    branch_factory: Any,
    user_factory: Any,
) -> None:
    center = center_factory()
    branch = branch_factory(center=center)
    director = user_factory(center=center, branch=branch, role=UserRole.DIRECTOR)

    client = auth_client(director)
    dash = client.get(f"/api/v1/reports/dashboard/?branch_id={branch.id}")
    groups = client.get(f"/api/v1/reports/groups/?branch_id={branch.id}")

    assert dash.status_code == 200
    assert groups.status_code == 200


def test_dashboard_blocks_other_center_branch_id(
    auth_client: Any,
    center_factory: Any,
    branch_factory: Any,
    user_factory: Any,
) -> None:
    center_a = center_factory(name="Center A")
    branch_a = branch_factory(center=center_a)
    director_a = user_factory(center=center_a, branch=branch_a, role=UserRole.DIRECTOR)

    center_b = center_factory(name="Center B")
    branch_b = branch_factory(center=center_b)

    client = auth_client(director_a)
    response = client.get(f"/api/v1/reports/dashboard/?branch_id={branch_b.id}")
    assert response.status_code in (400, 403, 404)


def test_send_daily_debt_reminders_is_idempotent(
    center_factory: Any,
    branch_factory: Any,
    user_factory: Any,
    course_factory: Any,
    group_factory: Any,
    student_factory: Any,
) -> None:
    center = center_factory()
    branch = branch_factory(center=center)
    teacher = user_factory(center=center, branch=branch, role=UserRole.TEACHER)
    student_user = user_factory(center=center, branch=branch, role=UserRole.STUDENT)
    course = course_factory(center=center, branch=branch, price=Decimal("1000000"))
    group = group_factory(center=center, branch=branch, course=course, teacher=teacher)
    student = student_factory(
        center=center,
        branch=branch,
        user=student_user,
        full_name="Qarzdor Talaba",
    )
    enrollment = Enrollment.objects.create(
        center=center,
        student=student,
        group=group,
        start_date=date.today(),
    )
    Charge.objects.create(
        center=center,
        enrollment=enrollment,
        for_month=date.today().replace(day=1),
        amount=Decimal("1000000"),
        description="Oylik to'lov",
    )
    Payment.objects.create(
        center=center,
        enrollment=enrollment,
        amount=Decimal("400000"),
        payment_date=date.today(),
        status=PaymentStatus.ACTIVE,
    )

    first_run = send_daily_debt_reminders()
    second_run = send_daily_debt_reminders()

    assert first_run == 1
    assert second_run == 0
    assert (
        Notification.objects.filter(
            center_id=center.id,
            user_id=student_user.id,
            notification_type=NotificationType.DEBT,
        ).count()
        == 1
    )
