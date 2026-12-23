from typing import Any

from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator
from rest_framework import serializers

from apps.users.models import CustomUser, UserRole

PHONE_VALIDATOR = RegexValidator(
    regex=r"^\+998\d{9}$",
    message="Telefon raqami +998XXXXXXXXX formatida bo'lishi kerak.",
)

CREATABLE_STAFF_ROLES: list[tuple[str, str]] = [
    (UserRole.ADMIN.value, UserRole.ADMIN.label),
    (UserRole.TEACHER.value, UserRole.TEACHER.label),
    (UserRole.ACCOUNTANT.value, UserRole.ACCOUNTANT.label),
]


class UserReadSerializer(serializers.ModelSerializer[CustomUser]):
    branch_name = serializers.CharField(
        source="branch.name",
        read_only=True,
        allow_null=True,
        default=None,
    )

    class Meta:
        model = CustomUser
        fields = (
            "id",
            "full_name",
            "phone_number",
            "role",
            "center_id",
            "branch_id",
            "branch_name",
            "created_at",
        )
        read_only_fields = fields


class StaffCreateSerializer(serializers.Serializer[dict[str, Any]]):
    full_name = serializers.CharField(max_length=255)
    phone_number = serializers.CharField(max_length=13, validators=[PHONE_VALIDATOR])
    password = serializers.CharField(write_only=True, min_length=8)
    role = serializers.ChoiceField(choices=CREATABLE_STAFF_ROLES)
    branch_id = serializers.UUIDField(required=False, allow_null=True, default=None)

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value


class StaffFilterSerializer(serializers.Serializer[dict[str, Any]]):
    branch_id = serializers.UUIDField(required=False)
