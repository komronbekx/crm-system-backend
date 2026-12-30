from typing import Any

from django.utils import timezone
from rest_framework import serializers

from apps.ai.serializers.common import LANG_CHOICES


def _default_month() -> str:
    return timezone.localdate().strftime("%Y-%m")


class AiParentReportPreviewRequestSerializer(serializers.Serializer[dict[str, Any]]):
    student_id = serializers.UUIDField()
    month = serializers.CharField(
        max_length=7,
        required=False,
        default=_default_month,
    )
    lang = serializers.ChoiceField(choices=LANG_CHOICES, required=False, default="uz")


class AiParentReportPreviewResponseSerializer(serializers.Serializer[dict[str, Any]]):
    text = serializers.CharField()
    telegram_connected = serializers.BooleanField()


class AiParentReportSendRequestSerializer(serializers.Serializer[dict[str, Any]]):
    student_id = serializers.UUIDField()
    month = serializers.CharField(
        max_length=7,
        required=False,
        default=_default_month,
    )
    text = serializers.CharField(max_length=4000)
