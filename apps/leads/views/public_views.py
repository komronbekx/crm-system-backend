from typing import Any

from django.db import models
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import Course
from apps.branches.models import Branch
from apps.core.validators import phone_validator
from apps.leads.models import Lead
from apps.users.models import Center, CustomUser, UserRole


class PublicLeadCreateSerializer(serializers.Serializer[dict[str, Any]]):
    full_name = serializers.CharField(max_length=150)
    phone_number = serializers.CharField(
        max_length=13,
        validators=[phone_validator],
    )
    note = serializers.CharField(required=False, allow_blank=True, default="")
    course_id = serializers.UUIDField(required=False, allow_null=True)
    branch_id = serializers.UUIDField(required=False, allow_null=True)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["source"] = serializers.CharField(
            max_length=32,
            required=False,
            default="website",
        )


def _resolve_lead_choice(field_name: str, preferred: str, fallback: str) -> str:
    field = Lead._meta.get_field(field_name)
    if not isinstance(field, models.Field):
        return fallback
    choices = list(field.choices or ())
    pref_lower = preferred.lower()
    for val, _ in choices:
        if str(val).lower() == pref_lower:
            return str(val)
    for val, _ in choices:
        if str(val).lower() == fallback.lower():
            return str(val)
    return str(choices[0][0]) if choices else fallback


class PublicLeadCreateView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()

    @extend_schema(
        tags=["Leads"],
        summary="Tashqi manbadan (Telegram, sayt, reklama) lid qabul qilish",
        request=PublicLeadCreateSerializer,
        responses={201: dict[str, Any]},
    )
    def post(self, request: Request) -> Response:
        api_key = request.headers.get("X-API-Key", "").strip()
        if not api_key:
            raise AuthenticationFailed("X-API-Key header talab qilinadi.")

        center = Center.objects.filter(lead_api_key=api_key, is_active=True).first()
        if center is None:
            raise AuthenticationFailed("Noto'g'ri yoki faol bo'lmagan API kalit.")

        serializer = PublicLeadCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        branch: Branch | None = None
        if data.get("branch_id"):
            branch = Branch.objects.filter(
                id=data["branch_id"],
                center_id=center.id,
                is_active=True,
            ).first()
        if branch is None:
            branch = Branch.objects.filter(
                center_id=center.id,
                is_active=True,
            ).first()

        course: Course | None = None
        if data.get("course_id"):
            course = Course.objects.filter(
                id=data["course_id"],
                center=center,
            ).first()

        lead = Lead.objects.create(
            center=center,
            branch=branch,
            course=course,
            full_name=data["full_name"].strip(),
            phone_number=data["phone_number"].strip(),
            status=_resolve_lead_choice("status", "new", "new"),
            source=_resolve_lead_choice(
                "source",
                str(data.get("source", "website")),
                "website",
            ),
            note=data.get("note", "").strip(),
        )
        return Response(
            {"ok": True, "id": str(lead.id)},
            status=status.HTTP_201_CREATED,
        )


class RegenerateLeadApiKeyView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        tags=["Settings"],
        summary="Markazning lid webhook API kalitini yangilash (faqat Direktor)",
        responses={200: dict[str, str]},
    )
    def post(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, CustomUser) or user.role != UserRole.DIRECTOR:
            raise PermissionDenied("Faqat Direktor API kalitni yangilashi mumkin.")
        if user.center is None:
            raise PermissionDenied("Foydalanuvchi o'quv markazga biriktirilmagan.")

        new_key = user.center.rotate_lead_api_key()
        return Response({"lead_api_key": new_key}, status=status.HTTP_200_OK)
