from typing import Any

from rest_framework import serializers

from apps.gamification.models import PointReason, PointTransaction
from apps.users.models import CustomUser


def _get_user_display_name(user: CustomUser | None) -> str:
    if user is None:
        return ""
    for attr in ("full_name", "phone_number", "username"):
        value = getattr(user, attr, "")
        if value:
            return str(value)
    return ""


class AwardPointSerializer(serializers.Serializer[dict[str, Any]]):
    student_id = serializers.UUIDField()
    group_id = serializers.UUIDField(required=False, allow_null=True)
    points = serializers.IntegerField(min_value=-500, max_value=500)
    reason = serializers.ChoiceField(
        choices=PointReason.choices,
        default=PointReason.ACTIVITY,
    )
    note = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
        default="",
    )

    def validate_points(self, value: int) -> int:
        if value == 0:
            raise serializers.ValidationError("Ball 0 ga teng bo'lishi mumkin emas.")
        return value


class PointTransactionSerializer(serializers.ModelSerializer[PointTransaction]):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    group_title = serializers.CharField(
        source="group.title",
        read_only=True,
        default="",
    )
    reason_label = serializers.CharField(source="get_reason_display", read_only=True)
    awarded_by_name = serializers.SerializerMethodField()

    class Meta:
        model = PointTransaction
        fields = [
            "id",
            "student",
            "student_name",
            "group",
            "group_title",
            "points",
            "reason",
            "reason_label",
            "note",
            "awarded_by",
            "awarded_by_name",
            "created_at",
        ]
        read_only_fields = fields

    def get_awarded_by_name(self, obj: PointTransaction) -> str:
        return _get_user_display_name(obj.awarded_by)
