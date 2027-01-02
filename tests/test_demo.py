from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.academics.models import Course, Enrollment, Group, Student
from apps.attendance.models.attendance import Attendance
from apps.attendance.models.lesson import Lesson
from apps.branches.models import Branch
from apps.core.management.commands.seed_demo import create_demo_workspace
from apps.core.tasks import cleanup_expired_demo_centers
from apps.finance.models import Charge, Payment
from apps.leads.models import Lead
from apps.users.models import Center

pytestmark = pytest.mark.django_db


def test_create_demo_workspace_populates_all_modules() -> None:
    director = create_demo_workspace()
    center = director.center
    assert center is not None
    assert center.is_demo is True

    assert Branch.objects.filter(center_id=center.id).count() == 2
    assert Course.objects.filter(center_id=center.id).count() == 3
    assert Group.objects.filter(center_id=center.id).count() == 3
    assert Student.objects.filter(center_id=center.id).count() == 12
    assert Enrollment.objects.filter(center_id=center.id).count() == 12
    assert Lesson.objects.filter(center_id=center.id).count() == 18
    assert Attendance.objects.filter(center_id=center.id).exists()
    assert Charge.objects.filter(center_id=center.id).exists()
    assert Payment.objects.filter(center_id=center.id).exists()
    assert Lead.objects.filter(center_id=center.id).count() == 7


def test_cleanup_expired_demo_centers_only_deletes_expired_demos(
    center_factory: Any,
) -> None:
    old_time = timezone.now() - timedelta(hours=30)

    expired_demo = create_demo_workspace().center
    assert expired_demo is not None
    Center.objects.filter(id=expired_demo.id).update(created_at=old_time)

    fresh_demo = create_demo_workspace().center
    assert fresh_demo is not None

    real_center = center_factory(is_demo=False)
    Center.objects.filter(id=real_center.id).update(created_at=old_time)

    deleted = cleanup_expired_demo_centers(hours=24)
    assert deleted == 1
    assert not Center.objects.filter(id=expired_demo.id).exists()
    assert not Lesson.objects.filter(center_id=expired_demo.id).exists()
    assert not Attendance.objects.filter(center_id=expired_demo.id).exists()
    assert Center.objects.filter(id=fresh_demo.id).exists()
    assert Center.objects.filter(id=real_center.id).exists()


def test_public_demo_login_returns_tokens(api_client: APIClient) -> None:
    response = api_client.post("/api/v1/public/demo-login/")
    assert response.status_code == 200
    assert "access" in response.data
    assert "refresh" in response.data


def test_public_demo_request_calls_telegram_mock(api_client: APIClient) -> None:
    payload = {
        "name": "Ali Valiyev",
        "center_name": "Test Academy",
        "phone_number": "+998901234567",
        "plan": "pro",
    }
    with patch(
        "apps.core.services.send_telegram_message", return_value=True
    ) as mock_send:
        response = api_client.post(
            "/api/v1/public/demo-requests/",
            payload,
            format="json",
        )

    assert response.status_code == 201
    mock_send.assert_called_once()


def test_public_demo_request_rejects_invalid_phone(api_client: APIClient) -> None:
    payload = {
        "name": "Ali Valiyev",
        "center_name": "Test Academy",
        "phone_number": "+998 90 123",
        "plan": "pro",
    }
    response = api_client.post(
        "/api/v1/public/demo-requests/",
        payload,
        format="json",
    )
    assert response.status_code == 400
