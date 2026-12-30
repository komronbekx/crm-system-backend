from django.http import HttpResponse
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.finance.containers import get_payment_export_service
from apps.finance.views.base import get_actor
from apps.users.models import UserRole

XLSX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class PaymentExportView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> HttpResponse:
        actor = get_actor(request)
        if actor.role not in (
            UserRole.DIRECTOR,
            UserRole.ADMIN,
            UserRole.ACCOUNTANT,
        ):
            raise PermissionDenied("To'lovlarni eksport qilish huquqingiz yo'q.")

        payload = get_payment_export_service().export_xlsx(
            actor=actor,
            branch_id=request.query_params.get("branch_id"),
            search=request.query_params.get("search", ""),
            status=request.query_params.get("status", ""),
            payment_type=request.query_params.get("payment_type", ""),
            date_from=request.query_params.get("date_from", ""),
            date_to=request.query_params.get("date_to", ""),
        )
        response = HttpResponse(payload, content_type=XLSX_CONTENT_TYPE)
        response["Content-Disposition"] = 'attachment; filename="payments.xlsx"'
        return response
