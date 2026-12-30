from uuid import UUID

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.containers import get_notification_service
from apps.notifications.serializers import (
    NotificationCampaignSerializer,
    NotificationReadSerializer,
    NotificationSendSerializer,
)
from apps.users.views.base import get_actor


class NotificationListView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        actor = get_actor(request)
        unread_count, items = get_notification_service().list_for_user(user=actor)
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
        unread_count = get_notification_service().get_unread_count(user=actor)
        return Response({"unread_count": unread_count}, status=status.HTTP_200_OK)


class NotificationMarkReadView(APIView):
    permission_classes = (IsAuthenticated,)

    def patch(self, request: Request, notification_id: UUID) -> Response:
        actor = get_actor(request)
        get_notification_service().mark_read(
            user=actor, notification_id=notification_id
        )
        return Response({"is_read": True}, status=status.HTTP_200_OK)


class NotificationMarkAllReadView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request: Request) -> Response:
        actor = get_actor(request)
        updated_count = get_notification_service().mark_all_read(user=actor)
        return Response({"updated_count": updated_count}, status=status.HTTP_200_OK)


class NotificationSendView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request: Request) -> Response:
        actor = get_actor(request)
        serializer = NotificationSendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        result = get_notification_service().send_manual(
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
        items = get_notification_service().list_campaigns(actor=actor)
        return Response(
            NotificationCampaignSerializer(items, many=True).data,
            status=status.HTTP_200_OK,
        )
