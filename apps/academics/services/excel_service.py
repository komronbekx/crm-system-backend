import io
import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from django.db import transaction
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet
from rest_framework.exceptions import ValidationError

from apps.academics.models import Student
from apps.branches.models import Branch
from apps.users.models import Center

HEADER_FILL = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
PHONE_RE = re.compile(r"^\+998\d{9}$")


@dataclass(frozen=True)
class ImportRowError:
    row: int
    error: str


@dataclass(frozen=True)
class StudentImportResult:
    created_count: int
    skipped_duplicates: int
    errors: list[ImportRowError]

    def to_dict(self) -> dict[str, Any]:
        return {
            "created_count": self.created_count,
            "skipped_duplicates": self.skipped_duplicates,
            "errors": [{"row": e.row, "error": e.error} for e in self.errors],
        }


def _style_sheet(ws: Worksheet, headers: list[str], widths: list[int]) -> None:
    ws.append(headers)
    ws.freeze_panes = "A2"
    ws.row_dimensions[1].height = 24
    for col_idx, width in enumerate(widths, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="left", vertical="center")
        ws.column_dimensions[get_column_letter(col_idx)].width = width


def _workbook_to_bytes(wb: Workbook) -> bytes:
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def normalize_uz_phone(raw: str) -> str | None:
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 9:
        digits = f"998{digits}"
    if len(digits) == 12 and digits.startswith("998"):
        formatted = f"+{digits}"
        if PHONE_RE.match(formatted):
            return formatted
    return None


def export_students_xlsx(students: Iterable[Student]) -> bytes:
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "O'quvchilar"

    _style_sheet(
        ws,
        headers=[
            "Ism familiya",
            "Telefon raqami",
            "Filial",
            "Akkaunt",
            "Qo'shilgan sana",
        ],
        widths=[30, 18, 22, 12, 20],
    )

    for student in students:
        branch_name = (
            student.branch.name if student.branch_id and student.branch else "—"
        )
        has_account = "Bor" if student.user_id else "Yo'q"
        created_str = student.created_at.strftime("%Y-%m-%d %H:%M")
        ws.append(
            [
                student.full_name,
                student.phone_number,
                branch_name,
                has_account,
                created_str,
            ]
        )

    return _workbook_to_bytes(wb)


def build_students_import_template() -> bytes:
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Import"

    _style_sheet(
        ws,
        headers=["full_name", "phone_number", "branch"],
        widths=[30, 20, 24],
    )
    ws.append(["Aliyev Vali", "+998901234567", ""])
    ws.append(["Karimova Malika", "909876543", ""])
    return _workbook_to_bytes(wb)


def import_students_from_xlsx(
    *,
    file_bytes: bytes,
    center_id: UUID,
    default_branch_id: UUID | None,
    restrict_branch_id: UUID | None = None,
) -> StudentImportResult:
    wb = load_workbook(filename=io.BytesIO(file_bytes), read_only=True, data_only=True)
    ws = wb.active
    if ws is None:
        return StudentImportResult(
            created_count=0,
            skipped_duplicates=0,
            errors=[ImportRowError(row=1, error="Excel faylda varaq topilmadi")],
        )

    existing_phones: set[str] = set(
        Student.objects.filter(center_id=center_id).values_list(
            "phone_number", flat=True
        )
    )
    seen_phones: set[str] = set()
    branch_map: dict[str, UUID] = {
        b.name.strip().lower(): b.id
        for b in Branch.objects.filter(center_id=center_id).only("id", "name")
    }

    to_create: list[Student] = []
    skipped_duplicates = 0
    errors: list[ImportRowError] = []

    rows = ws.iter_rows(values_only=True)
    header_row = next(rows, None)
    if not header_row:
        wb.close()
        return StudentImportResult(
            created_count=0,
            skipped_duplicates=0,
            errors=[ImportRowError(row=1, error="Fayl bo'sh")],
        )

    for row_idx, row in enumerate(rows, start=2):
        if not row or all(cell is None or str(cell).strip() == "" for cell in row):
            continue

        raw_name = str(row[0]).strip() if len(row) > 0 and row[0] is not None else ""
        raw_phone = str(row[1]).strip() if len(row) > 1 and row[1] is not None else ""
        raw_branch = str(row[2]).strip() if len(row) > 2 and row[2] is not None else ""

        if not raw_name:
            errors.append(ImportRowError(row=row_idx, error="Ism familiya bo'sh"))
            continue

        phone = normalize_uz_phone(raw_phone)
        if phone is None:
            errors.append(
                ImportRowError(
                    row=row_idx,
                    error=f"Telefon raqami noto'g'ri: {raw_phone}",
                )
            )
            continue

        if phone in existing_phones or phone in seen_phones:
            skipped_duplicates += 1
            continue

        branch_id = default_branch_id
        if raw_branch:
            matched = branch_map.get(raw_branch.lower())
            if matched is None:
                errors.append(
                    ImportRowError(
                        row=row_idx,
                        error=f"Filial topilmadi: {raw_branch}",
                    )
                )
                continue
            if restrict_branch_id is not None and matched != restrict_branch_id:
                errors.append(
                    ImportRowError(
                        row=row_idx,
                        error=f"Bu filialga import qilish huquqi yo'q: {raw_branch}",
                    )
                )
                continue
            branch_id = matched

        seen_phones.add(phone)
        to_create.append(
            Student(
                full_name=raw_name[:255],
                phone_number=phone,
                center_id=center_id,
                branch_id=branch_id,
            )
        )

    wb.close()

    if to_create:
        with transaction.atomic():
            center = Center.objects.select_for_update().get(pk=center_id)
            if center.is_subscription_expired:
                raise ValidationError(
                    {
                        "detail": (
                            "Obuna muddati tugagan. "
                            "Import qilish uchun tarifni yangilang."
                        )
                    }
                )
            student_limit = center.get_limit("students")
            if student_limit is not None:
                current_count = Student.objects.filter(center_id=center_id).count()
                available = max(student_limit - current_count, 0)
                if len(to_create) > available:
                    raise ValidationError(
                        {
                            "detail": (
                                f"Tarif bo'yicha o'quvchilar limiti ({student_limit}) "
                                f"oshib ketadi. Hozir: {current_count}, "
                                f"bo'sh joy: {available}, faylda: {len(to_create)}."
                            )
                        }
                    )
            Student.objects.bulk_create(to_create)

    return StudentImportResult(
        created_count=len(to_create),
        skipped_duplicates=skipped_duplicates,
        errors=errors,
    )
