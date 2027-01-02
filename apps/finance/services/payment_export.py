from uuid import UUID

from openpyxl import Workbook
from rest_framework.exceptions import ValidationError

from apps.academics.services.excel_service import _style_sheet, _workbook_to_bytes
from apps.branches.helpers import resolve_effective_branch_id
from apps.finance.models import PaymentStatus, PaymentType
from apps.finance.repositories import PaymentRepository
from apps.finance.services.common import require_center_id
from apps.users.models import CustomUser

TYPE_LABELS: dict[str, str] = {
    PaymentType.CASH.value: "Naqd",
    PaymentType.CARD.value: "Karta",
}
STATUS_LABELS: dict[str, str] = {
    PaymentStatus.ACTIVE.value: "Faol",
    PaymentStatus.CANCELLED.value: "Bekor qilingan",
}


class PaymentExportService:
    def __init__(self, repository: PaymentRepository) -> None:
        self._repository = repository

    def export_xlsx(
        self,
        *,
        actor: CustomUser,
        branch_id: str | None = None,
        search: str = "",
        status: str = "",
        payment_type: str = "",
        date_from: str = "",
        date_to: str = "",
    ) -> bytes:
        center_id = require_center_id(actor)
        requested_branch_id: UUID | None = None
        if branch_id and branch_id.strip():
            try:
                requested_branch_id = UUID(branch_id.strip())
            except ValueError as exc:
                raise ValidationError({"branch_id": "Noto'g'ri branch_id."}) from exc
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=requested_branch_id,
        )
        qs = self._repository.list_for_export(
            center_id=center_id,
            branch_id=effective_branch_id,
            search=search.strip(),
            status=status.strip(),
            payment_type=payment_type.strip(),
            date_from=date_from.strip(),
            date_to=date_to.strip(),
        )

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

        for payment in qs:
            student = payment.enrollment.student
            group = payment.enrollment.group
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
                    payment.created_at.strftime("%Y-%m-%d %H:%M"),
                ]
            )
        return _workbook_to_bytes(wb)
