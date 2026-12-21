from typing import Any

from rest_framework import serializers

from apps.users.models import Center


class ProfileUpdateSerializer(serializers.Serializer[dict[str, Any]]):
    full_name = serializers.CharField(max_length=150)


class ChangePasswordSerializer(serializers.Serializer[dict[str, Any]]):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)


class CenterSettingsSerializer(serializers.ModelSerializer[Center]):
    class Meta:
        model = Center
        fields = ("id", "name", "phone_number", "address")
        read_only_fields = ("id",)
