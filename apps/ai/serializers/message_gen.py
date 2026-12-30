from typing import Any

from rest_framework import serializers

from apps.ai.serializers.common import LANG_CHOICES


class AiGenerateMessageRequestSerializer(serializers.Serializer[dict[str, Any]]):
    message_type = serializers.ChoiceField(choices=("lead", "debtor"))
    recipient_name = serializers.CharField(max_length=160)
    context_text = serializers.CharField(max_length=500, required=False, default="")
    tone = serializers.ChoiceField(
        choices=("friendly", "formal", "urgent"),
        default="friendly",
    )
    lang = serializers.ChoiceField(choices=LANG_CHOICES, required=False, default="uz")


class AiGenerateMessageResponseSerializer(serializers.Serializer[dict[str, Any]]):
    message = serializers.CharField()
