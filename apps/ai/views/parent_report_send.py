from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.ai.containers import get_parent_report_delivery_service
from apps.ai.serializers import AiParentReportSendRequestSerializer
from apps.ai.services.parent_report_delivery import ParentReportDeliveryError
from apps.ai.views.base import ALLOWED_REPORT_ROLES, BaseAiView


class AiParentReportSendView(BaseAiView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        tags=["AI"],
        summary="Tayyorlangan oylik hisobotni ota-onaga Telegramdan yuborish",
        request=AiParentReportSendRequestSerializer,
    )
    def post(self, request: Request) -> Response:
        actor = self.get_actor(request)
        self.require_roles(actor, ALLOWED_REPORT_ROLES)
        center = self.require_center(actor)

        serializer = AiParentReportSendRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        delivery = get_parent_report_delivery_service()
        student = delivery.get_student(data["student_id"], center)

        try:
            delivery.send_to_telegram(
                student=student,
                center=center,
                month_str=data["month"],
                text=data["text"],
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except ParentReportDeliveryError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {"detail": "Oylik hisobot Telegramga yuborildi!"},
            status=status.HTTP_200_OK,
        )
