from datetime import date, timedelta
from typing import Any

import pytest

from apps.leads.models import Lead
from apps.users.models import UserRole
from apps.users.models.center import PlanType

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "url",
    [
        "/api/v1/courses/",
        "/api/v1/groups/",
        "/api/v1/students/",
        "/api/v1/enrollments/",
        "/api/v1/charges/",
        "/api/v1/payments/",
        "/api/v1/debtors/",
        "/api/v1/expenses/",
        "/api/v1/finance/profit/",
        "/api/v1/lessons/",
        "/api/v1/leads/",
        "/api/v1/reports/dashboard/",
        "/api/v1/reports/dashboard/analytics/",
        "/api/v1/reports/groups/",
        "/api/v1/notifications/",
        "/api/v1/notifications/unread-count/",
        "/api/v1/notifications/sent/",
        "/api/v1/search/?q=test",
    ],
)
def test_director_core_get_endpoints_return_200(
    url: str,
    auth_client: Any,
    center_factory: Any,
    branch_factory: Any,
    user_factory: Any,
) -> None:
    center = center_factory()
    branch = branch_factory(center=center)
    director = user_factory(center=center, branch=branch, role=UserRole.DIRECTOR)

    response = auth_client(director).get(url)
    assert response.status_code == 200, (
        f"{url} -> {response.status_code}: {response.data}"
    )


def test_student_create_blocked_when_subscription_expired(
    auth_client: Any,
    center_factory: Any,
    branch_factory: Any,
    user_factory: Any,
) -> None:
    center = center_factory(
        plan=PlanType.PRO,
        subscription_ends_at=date.today() - timedelta(days=2),
    )
    branch = branch_factory(center=center)
    director = user_factory(center=center, branch=branch, role=UserRole.DIRECTOR)

    response = auth_client(director).post(
        "/api/v1/students/",
        {
            "full_name": "Yangi O'quvchi",
            "phone_number": "+998901234500",
            "branch_id": str(branch.id),
        },
        format="json",
    )
    assert response.status_code == 403


def test_student_me_profile_access_rules(
    auth_client: Any,
    center_factory: Any,
    branch_factory: Any,
    user_factory: Any,
    student_factory: Any,
) -> None:
    center = center_factory()
    branch = branch_factory(center=center)
    director = user_factory(center=center, branch=branch, role=UserRole.DIRECTOR)
    student_user = user_factory(center=center, branch=branch, role=UserRole.STUDENT)
    student_factory(center=center, branch=branch, user=student_user, full_name="Ali")

    assert auth_client(director).get("/api/v1/students/me/profile/").status_code == 403
    assert (
        auth_client(student_user).get("/api/v1/students/me/profile/").status_code == 200
    )


def test_leads_are_tenant_isolated(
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
    lead_b = Lead.objects.create(
        center=center_b,
        branch=branch_b,
        full_name="Secret Lead B",
        phone_number="+998911234567",
    )

    client = auth_client(director_a)
    list_resp = client.get("/api/v1/leads/")
    assert list_resp.status_code == 200
    assert "Secret Lead B" not in str(list_resp.data)

    detail_resp = client.get(f"/api/v1/leads/{lead_b.id}/")
    assert detail_resp.status_code in (403, 404)
