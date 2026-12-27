from uuid import UUID

from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.models import Notification, NotificationCampaign
from apps.notifications.serializers import (
    NotificationCampaignSerializer,
    NotificationReadSerializer,
    NotificationSendSerializer,
)
from apps.notifications.services import (
    mark_all_notifications_read,
    mark_notification_read,
    send_manual_notification,
)
from apps.users.models import UserRole
from apps.users.views.base import get_actor


class NotificationListView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        actor = get_actor(request)
        qs = Notification.objects.filter(user=actor)
        unread_count = qs.filter(is_read=False).count()
        items = qs[:30]
        return Response(
            {
                "unread_count": unread_count,
                "results": NotificationReadSerializer(items, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class NotificationUnreadCountView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        actor = get_actor(request)
        unread_count = Notification.objects.filter(user=actor, is_read=False).count()
        return Response({"unread_count": unread_count}, status=status.HTTP_200_OK)


class NotificationMarkReadView(APIView):
    permission_classes = (IsAuthenticated,)

    def patch(self, request: Request, notification_id: UUID) -> Response:
        actor = get_actor(request)
        exists = Notification.objects.filter(id=notification_id, user=actor).exists()
        if not exists:
            raise NotFound("Bildirishnoma topilmadi.")
        mark_notification_read(user=actor, notification_id=notification_id)
        return Response({"is_read": True}, status=status.HTTP_200_OK)


class NotificationMarkAllReadView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request: Request) -> Response:
        actor = get_actor(request)
        updated_count = mark_all_notifications_read(user=actor)
        return Response({"updated_count": updated_count}, status=status.HTTP_200_OK)


class NotificationSendView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request: Request) -> Response:
        actor = get_actor(request)
        serializer = NotificationSendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        result = send_manual_notification(
            actor=actor,
            target=data["target"],
            title=data["title"],
            message=data["message"],
            notification_type=data["notification_type"],
            student_id=data.get("student_id"),
            group_id=data.get("group_id"),
        )
        return Response(result, status=status.HTTP_201_CREATED)


class NotificationCampaignListView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        actor = get_actor(request)
        if actor.role == UserRole.STUDENT:
            raise PermissionDenied("Bu bo'lim faqat xodimlar uchun.")
        if actor.center_id is None:
            return Response([], status=status.HTTP_200_OK)

        qs = NotificationCampaign.objects.filter(
            center_id=actor.center_id,
        ).select_related("created_by")
        if actor.role == UserRole.TEACHER:
            qs = qs.filter(created_by=actor)

        return Response(
            NotificationCampaignSerializer(qs[:50], many=True).data,
            status=status.HTTP_200_OK,
        )
