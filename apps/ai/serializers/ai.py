from typing import Any

from rest_framework import serializers


class AiChatMessageSerializer(serializers.Serializer[dict[str, Any]]):
    role = serializers.ChoiceField(choices=("user", "assistant"))
    content = serializers.CharField(max_length=2000)


class AiChatRequestSerializer(serializers.Serializer[dict[str, Any]]):
    message = serializers.CharField(max_length=2000)
    branch_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    history = AiChatMessageSerializer(many=True, required=False, default=list)


class AiChatResponseSerializer(serializers.Serializer[dict[str, Any]]):
    reply = serializers.CharField()


class AiDashboardInsightsRequestSerializer(serializers.Serializer[dict[str, Any]]):
    branch_id = serializers.UUIDField(required=False, allow_null=True, default=None)


class AiDashboardInsightsResponseSerializer(serializers.Serializer[dict[str, Any]]):
    summary = serializers.CharField()


class AiGenerateMessageRequestSerializer(serializers.Serializer[dict[str, Any]]):
    message_type = serializers.ChoiceField(choices=("lead", "debtor"))
    recipient_name = serializers.CharField(max_length=160)
    context_text = serializers.CharField(max_length=500, required=False, default="")
    tone = serializers.ChoiceField(
        choices=("friendly", "formal", "urgent"),
        default="friendly",
    )


class AiGenerateMessageResponseSerializer(serializers.Serializer[dict[str, Any]]):
    message = serializers.CharField()
