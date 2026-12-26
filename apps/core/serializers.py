import re

from rest_framework import serializers


class HealthResponseSerializer(serializers.Serializer):
    status = serializers.CharField(read_only=True)


class DemoRequestSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    center_name = serializers.CharField(max_length=150)
    phone_number = serializers.CharField(max_length=20)
    plan = serializers.CharField(max_length=50)
    comment = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        default="",
    )

    def validate_phone_number(self, value: str) -> str:
        if not re.fullmatch(r"\+998\d{9}", value):
            raise serializers.ValidationError(
                "Telefon raqami +998XXXXXXXXX formatida bo'lishi kerak.",
            )
        return value
