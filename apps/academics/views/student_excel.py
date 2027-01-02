from collections.abc import Mapping
from uuid import UUID

from django.core.files.uploadedfile import UploadedFile
from django.http import HttpResponse
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import Student
from apps.academics.services.excel_service import (
    build_students_import_template,
    export_students_xlsx,
    import_students_from_xlsx,
)
from apps.branches.helpers import resolve_effective_branch_id
from apps.users.models import CustomUser, UserRole

XLSX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
MAX_IMPORT_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
ALLOWED_ROLES = {UserRole.DIRECTOR, UserRole.ADMIN}


def _require_staff_center(user: object) -> tuple[CustomUser, UUID]:
    if not isinstance(user, CustomUser) or user.role not in ALLOWED_ROLES:
        raise PermissionDenied("Bu amal faqat direktor va admin uchun.")
    if user.center_id is None:
        raise ValidationError("Foydalanuvchi o'quv markazga biriktirilmagan.")
    return user, user.center_id


def _parse_optional_uuid(value: object, field_name: str) -> UUID | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        return UUID(str(value).strip())
    except ValueError as exc:
        raise ValidationError({field_name: f"Noto'g'ri {field_name}."}) from exc


def _xlsx_response(content: bytes, filename: str) -> HttpResponse:
    response = HttpResponse(content, content_type=XLSX_CONTENT_TYPE)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


class StudentExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> HttpResponse:
        actor, center_id = _require_staff_center(request.user)
        requested_branch_id = _parse_optional_uuid(
            request.query_params.get("branch_id"), "branch_id"
        )
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=requested_branch_id,
        )

        qs = Student.objects.filter(center_id=center_id).select_related("branch")
        if effective_branch_id is not None:
            qs = qs.filter(branch_id=effective_branch_id)

        search = request.query_params.get("search", "").strip()
        if search:
            qs = qs.filter(full_name__icontains=search)

        content = export_students_xlsx(qs.order_by("-created_at"))
        return _xlsx_response(content, "edulo-students.xlsx")


class StudentImportTemplateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> HttpResponse:
        _require_staff_center(request.user)
        content = build_students_import_template()
        return _xlsx_response(content, "edulo-students-template.xlsx")


class StudentImportView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request: Request) -> Response:
        actor, center_id = _require_staff_center(request.user)
        uploaded = request.FILES.get("file")
        if not isinstance(uploaded, UploadedFile):
            raise ValidationError("Excel fayl (.xlsx) yuborilmadi.")

        filename = (uploaded.name or "").lower()
        if not filename.endswith(".xlsx"):
            raise ValidationError("Faqat .xlsx formatidagi fayllar qabul qilinadi.")
        if uploaded.size and uploaded.size > MAX_IMPORT_FILE_SIZE:
            raise ValidationError("Fayl hajmi 5 MB dan oshmasligi kerak.")

        raw_branch = (
            request.data.get("branch_id") if isinstance(request.data, Mapping) else None
        )
        requested_branch_id = _parse_optional_uuid(raw_branch, "branch_id")
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=requested_branch_id,
        )
        restrict_branch_id = (
            effective_branch_id if actor.role == UserRole.ADMIN else None
        )

        try:
            result = import_students_from_xlsx(
                file_bytes=uploaded.read(),
                center_id=center_id,
                default_branch_id=effective_branch_id,
                restrict_branch_id=restrict_branch_id,
            )
        except ValidationError:
            raise
        except Exception as exc:
            raise ValidationError(f"Faylni o'qishda xatolik: {exc}") from exc

        return Response(result.to_dict())
