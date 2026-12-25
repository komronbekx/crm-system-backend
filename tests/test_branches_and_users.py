from typing import Any

import pytest
from rest_framework.test import APIClient

from apps.users.models import UserRole
from apps.users.models.center import PlanType

pytestmark = pytest.mark.django_db


def test_auth_login_and_me(
    api_client: APIClient,
    center_factory: Any,
    branch_factory: Any,
    user_factory: Any,
) -> None:
    center = center_factory()
    branch = branch_factory(center=center)
    user = user_factory(
        center=center,
        branch=branch,
        role=UserRole.DIRECTOR,
        password="ValidPassword123!",
    )

    bad = api_client.post(
        "/api/v1/auth/login/",
        {"phone_number": user.phone_number, "password": "wrong"},
        format="json",
    )
    assert bad.status_code in (400, 401)

    ok = api_client.post(
        "/api/v1/auth/login/",
        {"phone_number": user.phone_number, "password": "ValidPassword123!"},
        format="json",
    )
    assert ok.status_code == 200
    assert "access" in ok.data
    assert "refresh" in ok.data

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {ok.data['access']}")
    me = api_client.get("/api/v1/users/me/")
    assert me.status_code == 200
    assert me.data["phone_number"] == user.phone_number


def test_branch_create_enforces_start_plan_limit(
    auth_client: Any,
    center_factory: Any,
    user_factory: Any,
) -> None:
    center = center_factory(plan=PlanType.START)
    director = user_factory(center=center, role=UserRole.DIRECTOR)
    client = auth_client(director)

    first = client.post(
        "/api/v1/branches/",
        {
            "name": "Filial 1",
            "address": "Toshkent",
            "phone_number": "+998712000111",
        },
        format="json",
    )
    assert first.status_code == 201

    second = client.post(
        "/api/v1/branches/",
        {
            "name": "Filial 2",
            "address": "Samarqand",
            "phone_number": "+998712000222",
        },
        format="json",
    )
    assert second.status_code == 403


def test_branch_create_forbidden_for_teacher(
    auth_client: Any,
    center_factory: Any,
    branch_factory: Any,
    user_factory: Any,
) -> None:
    center = center_factory(plan=PlanType.PRO)
    branch = branch_factory(center=center)
    teacher = user_factory(center=center, branch=branch, role=UserRole.TEACHER)

    response = auth_client(teacher).post(
        "/api/v1/branches/",
        {
            "name": "Ruxsatsiz filial",
            "address": "Toshkent",
            "phone_number": "+998712000333",
        },
        format="json",
    )
    assert response.status_code == 403


def test_branches_and_staff_are_tenant_isolated(
    auth_client: Any,
    center_factory: Any,
    branch_factory: Any,
    user_factory: Any,
) -> None:
    center_a = center_factory(name="Center A")
    branch_a = branch_factory(center=center_a, name="A Branch")
    director_a = user_factory(center=center_a, branch=branch_a, role=UserRole.DIRECTOR)

    center_b = center_factory(name="Center B")
    branch_b = branch_factory(center=center_b, name="B Branch")
    user_factory(
        center=center_b, branch=branch_b, role=UserRole.TEACHER, full_name="B Teacher"
    )

    client = auth_client(director_a)
    branches_resp = client.get("/api/v1/branches/")
    assert branches_resp.status_code == 200
    assert str(branch_a.id) in str(branches_resp.data)
    assert str(branch_b.id) not in str(branches_resp.data)

    detail_b = client.get(f"/api/v1/branches/{branch_b.id}/")
    assert detail_b.status_code in (403, 404)

    staff_resp = client.get("/api/v1/users/staff/")
    assert staff_resp.status_code == 200
    assert "B Teacher" not in str(staff_resp.data)


def test_staff_create_enforces_start_plan_limit(
    auth_client: Any,
    center_factory: Any,
    branch_factory: Any,
    user_factory: Any,
) -> None:
    center = center_factory(plan=PlanType.START)
    branch = branch_factory(center=center)
    director = user_factory(center=center, branch=branch, role=UserRole.DIRECTOR)
    for _ in range(4):
        user_factory(center=center, branch=branch, role=UserRole.TEACHER)

    response = auth_client(director).post(
        "/api/v1/users/staff/",
        {
            "full_name": "Ortiqcha Xodim",
            "phone_number": "+998901112233",
            "password": "StrongPassword123!",
            "role": UserRole.TEACHER,
            "branch_id": str(branch.id),
        },
        format="json",
    )
    assert response.status_code == 403
