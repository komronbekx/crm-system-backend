from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import uuid4

import pytest
from rest_framework.test import APIClient

from apps.academics.models import Course, Group, Student
from apps.branches.models import Branch
from apps.users.models import Center, CustomUser, UserRole
from apps.users.models.center import PlanType


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture
def auth_client(api_client: APIClient) -> Callable[[CustomUser], APIClient]:
    def _make(user: CustomUser) -> APIClient:
        api_client.force_authenticate(user=user)
        return api_client

    return _make


@pytest.fixture
def center_factory() -> Callable[..., Center]:
    def _create(
        *,
        name: str | None = None,
        plan: str = PlanType.PRO,
        is_demo: bool = False,
        subscription_ends_at: date | None = None,
    ) -> Center:
        suffix = uuid4().hex[:6]
        return Center.objects.create(
            name=name or f"Test Center {suffix}",
            plan=plan,
            is_demo=is_demo,
            subscription_ends_at=subscription_ends_at,
        )

    return _create


@pytest.fixture
def branch_factory() -> Callable[..., Branch]:
    def _create(
        *,
        center: Center,
        name: str = "Asosiy filial",
        is_active: bool = True,
    ) -> Branch:
        num = int(uuid4().int % 8999999 + 1000000)
        return Branch.objects.create(
            center_id=center.id,
            name=name,
            address="Toshkent",
            phone_number=f"+99871{num:07d}",
            is_active=is_active,
        )

    return _create


@pytest.fixture
def user_factory() -> Callable[..., CustomUser]:
    def _create(
        *,
        center: Center,
        branch: Branch | None = None,
        role: UserRole = UserRole.DIRECTOR,
        full_name: str = "Test User",
        is_active: bool = True,
        password: str = "StrongPass123!",
    ) -> CustomUser:
        num = int(uuid4().int % 8999999 + 1000000)
        user = CustomUser.objects.create_user(
            phone_number=f"+99899{num:07d}",
            password=password,
            full_name=full_name,
            role=role,
            center=center,
            branch=branch,
            is_active=is_active,
        )
        return user

    return _create


@pytest.fixture
def course_factory() -> Callable[..., Course]:
    def _create(
        *,
        center: Center,
        branch: Branch,
        title: str = "Python Backend",
        price: Decimal = Decimal("1000000"),
    ) -> Course:
        return Course.objects.create(
            center=center,
            branch=branch,
            title=title,
            description="Test kurs",
            price=price,
        )

    return _create


@pytest.fixture
def group_factory() -> Callable[..., Group]:
    def _create(
        *,
        center: Center,
        branch: Branch,
        course: Course,
        teacher: CustomUser,
        title: str = "Python-01",
    ) -> Group:
        return Group.objects.create(
            center=center,
            branch=branch,
            course=course,
            teacher=teacher,
            title=title,
        )

    return _create


@pytest.fixture
def student_factory() -> Callable[..., Student]:
    def _create(
        *,
        center: Center,
        branch: Branch,
        full_name: str = "Test Student",
        **kwargs: Any,
    ) -> Student:
        num = int(uuid4().int % 8999999 + 1000000)
        return Student.objects.create(
            center=center,
            branch=branch,
            full_name=full_name,
            phone_number=f"+99890{num:07d}",
            **kwargs,
        )

    return _create
