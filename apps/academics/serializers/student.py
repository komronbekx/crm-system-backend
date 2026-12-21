from typing import Any

from rest_framework import serializers

from apps.academics.models import Student
from apps.users.serializers.user import PHONE_VALIDATOR


class StudentReadSerializer(serializers.ModelSerializer[Student]):
    branch_name = serializers.CharField(
        source="branch.name",
        read_only=True,
        allow_null=True,
        default=None,
    )

    class Meta:
        model = Student
        fields = (
            "id",
            "full_name",
            "phone_number",
            "branch_id",
            "branch_name",
            "center_id",
            "created_at",
        )
        read_only_fields = fields


class StudentWriteSerializer(serializers.Serializer[dict[str, Any]]):
    full_name = serializers.CharField(max_length=255)
    phone_number = serializers.CharField(max_length=13, validators=[PHONE_VALIDATOR])
    branch_id = serializers.UUIDField(required=False, allow_null=True, default=None)


class StudentFilterSerializer(serializers.Serializer[dict[str, Any]]):
    search = serializers.CharField(required=False, allow_blank=True)
    branch_id = serializers.UUIDField(required=False)
