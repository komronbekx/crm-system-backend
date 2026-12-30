from typing import Any

from rest_framework import serializers

from apps.core.validators import phone_validator


class PublicLeadCreateSerializer(serializers.Serializer[dict[str, Any]]):
    full_name = serializers.CharField(max_length=150)
    phone_number = serializers.CharField(
        max_length=13,
        validators=[phone_validator],
    )
    note = serializers.CharField(required=False, allow_blank=True, default="")
    course_id = serializers.UUIDField(required=False, allow_null=True)
    branch_id = serializers.UUIDField(required=False, allow_null=True)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["source"] = serializers.CharField(
            max_length=32,
            required=False,
            default="website",
        )
