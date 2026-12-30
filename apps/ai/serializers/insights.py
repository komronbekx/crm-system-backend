from typing import Any

from rest_framework import serializers

from apps.ai.serializers.common import LANG_CHOICES


class AiDashboardInsightsRequestSerializer(serializers.Serializer[dict[str, Any]]):
    branch_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    lang = serializers.ChoiceField(choices=LANG_CHOICES, required=False, default="uz")


class AiDashboardInsightsResponseSerializer(serializers.Serializer[dict[str, Any]]):
    summary = serializers.CharField()
