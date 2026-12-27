from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import UUID

from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.branches.helpers import resolve_effective_branch_id
from apps.finance.models.salary import TeacherPayroll, TeacherSalarySetting
from apps.finance.services.salary_service import (
    calculate_monthly_payrolls,
    mark_payroll_paid,
    upsert_salary_setting,
)
from apps.users.models import CustomUser, UserRole

MANAGE_ROLES = {UserRole.DIRECTOR, UserRole.ACCOUNTANT}


def _require_manager(user: object) -> tuple[CustomUser, UUID]:
    if not isinstance(user, CustomUser) or user.role not in MANAGE_ROLES:
        raise PermissionDenied("Bu amal faqat direktor va buxgalter uchun.")
    if user.center_id is None:
        raise ValidationError("Foydalanuvchi o'quv markazga biriktirilmagan.")
    return user, user.center_id


def _parse_month(raw: str) -> date:
    value = raw.strip()
    if len(value) == 7:
        value = f"{value}-01"
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValidationError("Oy formati YYYY-MM bo'lishi kerak.") from exc
    return date(parsed.year, parsed.month, 1)


def _serialize_setting(setting: TeacherSalarySetting) -> dict[str, Any]:
    return {
        "id": str(setting.id),
        "teacher_id": str(setting.teacher_id),
        "teacher_name": setting.teacher.full_name,
        "salary_type": setting.salary_type,
        "rate": str(setting.rate),
        "updated_at": setting.updated_at.isoformat(),
    }


def _serialize_payroll(payroll: TeacherPayroll) -> dict[str, Any]:
    return {
        "id": str(payroll.id),
        "teacher_id": str(payroll.teacher_id),
        "teacher_name": payroll.teacher.full_name,
        "branch_id": str(payroll.branch_id) if payroll.branch_id else None,
        "for_month": payroll.for_month.strftime("%Y-%m"),
        "salary_type": payroll.salary_type,
        "rate": str(payroll.rate),
        "lessons_count": payroll.lessons_count,
        "payments_sum": str(payroll.payments_sum),
        "amount": str(payroll.amount),
        "status": payroll.status,
        "expense_id": str(payroll.expense_id) if payroll.expense_id else None,
        "paid_at": payroll.paid_at.isoformat() if payroll.paid_at else None,
    }


class TeacherSalarySettingListUpsertView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        actor, center_id = _require_manager(request.user)
        branch_param = request.query_params.get("branch_id")
        requested_branch_id = UUID(branch_param) if branch_param else None
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=requested_branch_id,
        )

        teachers_qs = CustomUser.objects.filter(
            center_id=center_id,
            role=UserRole.TEACHER,
            is_active=True,
        ).order_by("full_name")
        if effective_branch_id is not None:
            teachers_qs = teachers_qs.filter(branch_id=effective_branch_id)

        settings_map = {
            s.teacher_id: s
            for s in TeacherSalarySetting.objects.filter(center_id=center_id)
        }

        items: list[dict[str, Any]] = []
        for teacher in teachers_qs:
            setting = settings_map.get(teacher.id)
            items.append(
                {
                    "teacher_id": str(teacher.id),
                    "teacher_name": teacher.full_name,
                    "salary_type": setting.salary_type if setting else None,
                    "rate": str(setting.rate) if setting else None,
                }
            )
        return Response(items)

    def post(self, request: Request) -> Response:
        _, center_id = _require_manager(request.user)
        data = request.data
        if not isinstance(data, dict):
            raise ValidationError("Noto'g'ri so'rov.")

        try:
            teacher_id = UUID(str(data.get("teacher_id", "")))
            rate = Decimal(str(data.get("rate", "")))
        except (ValueError, InvalidOperation) as exc:
            raise ValidationError("teacher_id yoki rate noto'g'ri.") from exc

        salary_type = str(data.get("salary_type", "")).strip()
        setting = upsert_salary_setting(
            center_id=center_id,
            teacher_id=teacher_id,
            salary_type=salary_type,
            rate=rate,
        )
        return Response(_serialize_setting(setting))


class TeacherPayrollListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, CustomUser) or user.center_id is None:
            raise PermissionDenied("Ruxsat yo'q.")

        qs = TeacherPayroll.objects.filter(center_id=user.center_id).select_related(
            "teacher"
        )
        if user.role == UserRole.TEACHER:
            qs = qs.filter(teacher_id=user.id)
        elif user.role in MANAGE_ROLES:
            branch_param = request.query_params.get("branch_id")
            requested_branch_id = UUID(branch_param) if branch_param else None
            effective_branch_id = resolve_effective_branch_id(
                actor=user,
                requested_branch_id=requested_branch_id,
            )
            if effective_branch_id is not None:
                qs = qs.filter(branch_id=effective_branch_id)
        else:
            raise PermissionDenied("Ruxsat yo'q.")

        month_param = request.query_params.get("month", "").strip()
        if month_param:
            qs = qs.filter(for_month=_parse_month(month_param))

        return Response([_serialize_payroll(p) for p in qs])


class TeacherPayrollCalculateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        actor, center_id = _require_manager(request.user)
        data = request.data
        if not isinstance(data, dict):
            raise ValidationError("Noto'g'ri so'rov.")

        for_month = _parse_month(str(data.get("for_month", "")))
        branch_param = data.get("branch_id")
        requested_branch_id = UUID(str(branch_param)) if branch_param else None
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=requested_branch_id,
        )

        updated_count, skipped_paid = calculate_monthly_payrolls(
            center_id=center_id,
            for_month=for_month,
            branch_id=effective_branch_id,
        )
        return Response(
            {
                "updated_count": updated_count,
                "skipped_paid": skipped_paid,
                "for_month": for_month.strftime("%Y-%m"),
            }
        )


class TeacherPayrollPayView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request, payroll_id: UUID) -> Response:
        actor, _ = _require_manager(request.user)
        payroll = mark_payroll_paid(actor=actor, payroll_id=payroll_id)
        return Response(_serialize_payroll(payroll))
