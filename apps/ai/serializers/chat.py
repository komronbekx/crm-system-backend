from typing import Any

from rest_framework import serializers

from apps.ai.serializers.common import LANG_CHOICES


class AiChatMessageSerializer(serializers.Serializer[dict[str, Any]]):
    role = serializers.ChoiceField(choices=("user", "assistant"))
    content = serializers.CharField(max_length=2000)


class AiChatRequestSerializer(serializers.Serializer[dict[str, Any]]):
    message = serializers.CharField(max_length=2000)
    branch_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    history = AiChatMessageSerializer(many=True, required=False, default=list)
    lang = serializers.ChoiceField(choices=LANG_CHOICES, required=False, default="uz")


class AiChatResponseSerializer(serializers.Serializer[dict[str, Any]]):
    reply = serializers.CharField()
