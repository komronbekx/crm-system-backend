from typing import Any

from rest_framework import serializers

from apps.branches.models import Branch


class BranchReadSerializer(serializers.ModelSerializer[Branch]):
    class Meta:
        model = Branch
        fields = (
            "id",
            "center_id",
            "name",
            "address",
            "phone_number",
            "is_active",
            "created_at",
        )
        read_only_fields = fields


class BranchCreateSerializer(serializers.Serializer[dict[str, Any]]):
    name = serializers.CharField(max_length=150)
    address = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )
    phone_number = serializers.CharField(
        max_length=20, required=False, allow_blank=True, default=""
    )


class BranchUpdateSerializer(serializers.Serializer[dict[str, Any]]):
    name = serializers.CharField(max_length=150, required=False)
    address = serializers.CharField(max_length=255, required=False, allow_blank=True)
    phone_number = serializers.CharField(
        max_length=20, required=False, allow_blank=True
    )
    is_active = serializers.BooleanField(required=False)


class BranchFilterSerializer(serializers.Serializer[dict[str, Any]]):
    is_active = serializers.BooleanField(required=False, allow_null=True, default=None)
