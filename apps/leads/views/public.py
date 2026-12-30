from typing import Any

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from apps.leads.containers import get_public_lead_service
from apps.users.models import CustomUser, UserRole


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
        return Response(
            get_public_lead_service().get_link_info(actor.center),
            status=status.HTTP_200_OK,
        )


class PublicLeadApplyView(APIView):
    """Login talab qilmaydigan ochiq ariza formasi (GET: kurs/filial, POST: yangi lid)."""

    permission_classes = (AllowAny,)
    throttle_classes = (AnonRateThrottle,)

    def get(self, request: Request, api_key: str) -> Response:
        return Response(
            get_public_lead_service().get_form_options(api_key),
            status=status.HTTP_200_OK,
        )

    def post(self, request: Request, api_key: str) -> Response:
        data: dict[str, Any] = request.data if isinstance(request.data, dict) else {}
        get_public_lead_service().submit_application(api_key=api_key, data=data)
        return Response(
            {"detail": "Arizangiz qabul qilindi! Tez orada bog'lanamiz."},
            status=status.HTTP_201_CREATED,
        )
