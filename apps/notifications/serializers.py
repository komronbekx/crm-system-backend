from typing import Any

from rest_framework import serializers

from apps.notifications.models import (
    Notification,
    NotificationCampaign,
    NotificationType,
)


class NotificationReadSerializer(serializers.ModelSerializer[Notification]):
    class Meta:
        model = Notification
        fields = (
            "id",
            "title",
            "message",
            "notification_type",
            "link",
            "is_read",
            "created_at",
        )
        read_only_fields = fields


class NotificationSendSerializer(serializers.Serializer[dict[str, Any]]):
    TARGET_CHOICES = (
        ("student", "Bitta o'quvchi"),
        ("group", "Guruh o'quvchilari"),
        ("all_students", "Barcha o'quvchilar"),
    )

    target = serializers.ChoiceField(choices=TARGET_CHOICES)
    student_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    group_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    title = serializers.CharField(max_length=160)
    message = serializers.CharField(max_length=2000)
    notification_type = serializers.ChoiceField(
        choices=NotificationType.choices,
        default=NotificationType.SYSTEM,
    )

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        target = attrs["target"]
        if target == "student" and attrs.get("student_id") is None:
            raise serializers.ValidationError(
                {"student_id": "O'quvchini tanlash shart."}
            )
        if target == "group" and attrs.get("group_id") is None:
            raise serializers.ValidationError({"group_id": "Guruhni tanlash shart."})
        return attrs


class NotificationCampaignSerializer(serializers.ModelSerializer[NotificationCampaign]):
    created_by_name = serializers.CharField(
        source="created_by.full_name",
        read_only=True,
        allow_null=True,
        default=None,
    )

    class Meta:
        model = NotificationCampaign
        fields = (
            "id",
            "target",
            "target_label",
            "notification_type",
            "title",
            "message",
            "sent_count",
            "skipped_count",
            "created_by_name",
            "created_at",
        )
        read_only_fields = fields
