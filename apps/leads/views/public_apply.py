import re
from typing import Any
from uuid import UUID

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from apps.academics.models import Course
from apps.branches.models import Branch
from apps.leads.models import Lead, LeadSource, LeadStatus
from apps.users.models import Center, CustomUser, UserRole


def _normalize_uz_phone(raw: str) -> str | None:
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 9:
        return f"+998{digits}"
    if len(digits) == 12 and digits.startswith("998"):
        return f"+{digits}"
    return None


def _parse_uuid(raw: Any) -> UUID | None:
    if not raw:
        return None
    try:
        return UUID(str(raw).strip())
    except ValueError:
        return None


class PublicLeadLinkView(APIView):
    """Autentifikatsiyadan o'tgan xodimga markazning ochiq ariza kalitini beradi."""

    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        actor = request.user
        if not isinstance(actor, CustomUser) or actor.center is None:
            return Response(
                {"detail": "Ruxsat yo'q."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if actor.role not in (UserRole.DIRECTOR, UserRole.ADMIN, UserRole.ACCOUNTANT):
            return Response(
                {"detail": "Bu amalga ruxsatingiz yo'q."},
                status=status.HTTP_403_FORBIDDEN,
            )
        center = actor.center
        if not center.lead_api_key:
            center.save(update_fields=["lead_api_key"])
        return Response(
            {
                "center_name": center.name,
                "lead_api_key": center.lead_api_key,
            },
            status=status.HTTP_200_OK,
        )


class PublicLeadApplyView(APIView):
    """Login talab qilmaydigan ochiq ariza formasi (GET: kurs/filial, POST: yangi lid)."""

    permission_classes = (AllowAny,)
    throttle_classes = (AnonRateThrottle,)

    def _get_center(self, api_key: str) -> Center:
        return get_object_or_404(Center, lead_api_key=api_key, is_active=True)

    def get(self, request: Request, api_key: str) -> Response:
        center = self._get_center(api_key)
        courses = [
            {
                "id": str(c.id),
                "title": c.title,
                "price": str(getattr(c, "price", "") or ""),
            }
            for c in Course.objects.filter(center=center).order_by("title")
        ]
        branches = [
            {
                "id": str(b.id),
                "name": b.name,
            }
            for b in Branch.objects.filter(center_id=center.id).order_by("name")
        ]
        return Response(
            {
                "center_name": center.name,
                "courses": courses,
                "branches": branches,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request: Request, api_key: str) -> Response:
        center = self._get_center(api_key)
        data: dict[str, Any] = request.data if isinstance(request.data, dict) else {}

        full_name = str(data.get("full_name", "")).strip()
        phone = _normalize_uz_phone(str(data.get("phone_number", "")))
        note = str(data.get("note", "")).strip()[:500]

        if len(full_name) < 2:
            return Response(
                {"detail": "Ism-familiyangizni kiriting."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not phone:
            return Response(
                {"detail": "Telefon raqamni to'g'ri kiriting (+998XXXXXXXXX)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        course: Course | None = None
        course_uuid = _parse_uuid(data.get("course_id"))
        if course_uuid is not None:
            course = Course.objects.filter(id=course_uuid, center=center).first()

        branch: Branch | None = None
        branch_uuid = _parse_uuid(data.get("branch_id"))
        if branch_uuid is not None:
            branch = Branch.objects.filter(id=branch_uuid, center_id=center.id).first()

        Lead.objects.create(
            center=center,
            branch=branch,
            course=course,
            full_name=full_name,
            phone_number=phone,
            status=LeadStatus.NEW,
            source=LeadSource.WEBSITE,
            note=note,
        )

        return Response(
            {"detail": "Arizangiz qabul qilindi! Tez orada bog'lanamiz."},
            status=status.HTTP_201_CREATED,
        )
