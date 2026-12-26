from datetime import date
from uuid import UUID

from django.db.models import Q
from django.http import HttpResponse
from openpyxl import Workbook
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.academics.services.excel_service import _style_sheet, _workbook_to_bytes
from apps.branches.helpers import resolve_effective_branch_id
from apps.finance.models import Payment, PaymentStatus, PaymentType
from apps.users.models import CustomUser, UserRole

XLSX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
ALLOWED_ROLES = {UserRole.DIRECTOR, UserRole.ADMIN, UserRole.ACCOUNTANT}
TYPE_LABELS: dict[str, str] = {
    PaymentType.CASH.value: "Naqd",
    PaymentType.CARD.value: "Karta",
}
STATUS_LABELS: dict[str, str] = {
    PaymentStatus.ACTIVE.value: "Faol",
    PaymentStatus.CANCELLED.value: "Bekor qilingan",
}


class PaymentExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> HttpResponse:
        user = request.user
        if not isinstance(user, CustomUser) or user.role not in ALLOWED_ROLES:
            raise PermissionDenied("Bu amalga ruxsatingiz yo'q.")
        if user.center_id is None:
            raise ValidationError("Foydalanuvchi o'quv markazga biriktirilmagan.")

        branch_param = request.query_params.get("branch_id")
        requested_branch_id = UUID(branch_param) if branch_param else None
        effective_branch_id = resolve_effective_branch_id(
            actor=user,
            requested_branch_id=requested_branch_id,
        )

        qs = Payment.objects.filter(center_id=user.center_id).select_related(
            "enrollment__student",
            "enrollment__group",
        )
        if effective_branch_id is not None:
            qs = qs.filter(enrollment__group__branch_id=effective_branch_id)

        search = request.query_params.get("search", "").strip()
        if search:
            qs = qs.filter(
                Q(enrollment__student__full_name__icontains=search)
                | Q(enrollment__student__phone_number__icontains=search)
            )

        status_param = request.query_params.get("status", "").strip()
        if status_param:
            qs = qs.filter(status=status_param)

        payment_type = request.query_params.get("payment_type", "").strip()
        if payment_type:
            qs = qs.filter(payment_type=payment_type)

        date_from = request.query_params.get("date_from", "").strip()
        if date_from:
            qs = qs.filter(created_at__date__gte=date.fromisoformat(date_from))

        date_to = request.query_params.get("date_to", "").strip()
        if date_to:
            qs = qs.filter(created_at__date__lte=date.fromisoformat(date_to))

        wb = Workbook()
        ws = wb.active
        assert ws is not None
        ws.title = "To'lovlar"

        _style_sheet(
            ws,
            headers=[
                "O'quvchi",
                "Telefon",
                "Guruh",
                "Summa (so'm)",
                "To'lov turi",
                "Holat",
                "Sana",
            ],
            widths=[28, 18, 22, 16, 14, 16, 20],
        )

        for payment in qs.order_by("-created_at"):
            student = payment.enrollment.student
            group = payment.enrollment.group
            date_val = payment.created_at.strftime("%Y-%m-%d %H:%M")
            ws.append(
                [
                    student.full_name,
                    student.phone_number,
                    str(group),
                    float(payment.amount),
                    TYPE_LABELS.get(
                        str(payment.payment_type), str(payment.payment_type)
                    ),
                    STATUS_LABELS.get(str(payment.status), str(payment.status)),
                    date_val,
                ]
            )

        content = _workbook_to_bytes(wb)
        response = HttpResponse(content, content_type=XLSX_CONTENT_TYPE)
        response["Content-Disposition"] = 'attachment; filename="edulo-payments.xlsx"'
        return response
