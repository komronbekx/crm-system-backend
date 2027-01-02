from typing import Any
from uuid import UUID

from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.branches.helpers import resolve_effective_branch_id
from apps.finance.containers import get_salary_service
from apps.finance.models.salary import TeacherPayroll, TeacherSalarySetting
from apps.finance.serializers.salary import (
    PayrollCalculateSerializer,
    SalarySettingUpsertSerializer,
)
from apps.finance.services.salary import parse_salary_month
from apps.users.models import CustomUser, UserRole

MANAGE_ROLES = {UserRole.DIRECTOR, UserRole.ACCOUNTANT}


def _require_manager(user: object) -> tuple[CustomUser, UUID]:
    if not isinstance(user, CustomUser) or user.role not in MANAGE_ROLES:
        raise PermissionDenied("Bu amal faqat direktor va buxgalter uchun.")
    if user.center_id is None:
        raise ValidationError("Foydalanuvchi o'quv markazga biriktirilmagan.")
    return user, user.center_id


def _parse_optional_uuid(
    value: str | None, field_name: str = "branch_id"
) -> UUID | None:
    if value is None or value.strip() == "":
        return None
    try:
        return UUID(value.strip())
    except ValueError as exc:
        raise ValidationError({field_name: f"Noto'g'ri {field_name}."}) from exc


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
        requested_branch_id = _parse_optional_uuid(
            request.query_params.get("branch_id"), "branch_id"
        )
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=requested_branch_id,
        )
        items = get_salary_service().list_teacher_settings(
            center_id=center_id,
            branch_id=effective_branch_id,
        )
        return Response(items)

    def post(self, request: Request) -> Response:
        _, center_id = _require_manager(request.user)
        serializer = SalarySettingUpsertSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        setting = get_salary_service().upsert_setting(
            center_id=center_id,
            teacher_id=data["teacher_id"],
            salary_type=data["salary_type"].strip(),
            rate=data["rate"],
        )
        return Response(_serialize_setting(setting))


class TeacherPayrollListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, CustomUser) or user.center_id is None:
            raise PermissionDenied("Ruxsat yo'q.")

        teacher_id: UUID | None = None
        branch_id: UUID | None = None
        if user.role == UserRole.TEACHER:
            teacher_id = user.id
        elif user.role in MANAGE_ROLES:
            requested_branch_id = _parse_optional_uuid(
                request.query_params.get("branch_id"), "branch_id"
            )
            branch_id = resolve_effective_branch_id(
                actor=user,
                requested_branch_id=requested_branch_id,
            )
        else:
            raise PermissionDenied("Ruxsat yo'q.")

        qs = get_salary_service().list_payrolls(
            center_id=user.center_id,
            teacher_id=teacher_id,
            branch_id=branch_id,
            month_param=request.query_params.get("month", ""),
        )
        return Response([_serialize_payroll(p) for p in qs])


class TeacherPayrollCalculateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        actor, center_id = _require_manager(request.user)
        serializer = PayrollCalculateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        for_month = parse_salary_month(data["for_month"])
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=data.get("branch_id"),
        )
        updated_count, skipped_paid = get_salary_service().calculate_monthly(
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
        payroll = get_salary_service().mark_paid(actor=actor, payroll_id=payroll_id)
        return Response(_serialize_payroll(payroll))
