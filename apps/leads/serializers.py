from decimal import Decimal
from typing import Any

from rest_framework import serializers

from apps.leads.models import Lead, LeadSource, LeadStatus
from apps.users.serializers.user import PHONE_VALIDATOR


class LeadReadSerializer(serializers.ModelSerializer[Lead]):
    course_title = serializers.CharField(
        source="course.title",
        read_only=True,
        allow_null=True,
        default=None,
    )
    branch_name = serializers.CharField(
        source="branch.name",
        read_only=True,
        allow_null=True,
        default=None,
    )

    class Meta:
        model = Lead
        fields = (
            "id",
            "full_name",
            "phone_number",
            "status",
            "source",
            "course_id",
            "course_title",
            "note",
            "branch_id",
            "branch_name",
            "converted_student_id",
            "center_id",
            "created_at",
        )
        read_only_fields = fields


class LeadWriteSerializer(serializers.Serializer[dict[str, Any]]):
    full_name = serializers.CharField(max_length=255)
    phone_number = serializers.CharField(max_length=13, validators=[PHONE_VALIDATOR])
    status = serializers.ChoiceField(
        choices=LeadStatus.choices,
        default=LeadStatus.NEW,
    )
    course_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    note = serializers.CharField(required=False, allow_blank=True, default="")
    branch_id = serializers.UUIDField(required=False, allow_null=True, default=None)

    def get_fields(self) -> dict[str, serializers.Field[Any, Any, Any, Any]]:
        fields = super().get_fields()
        fields["source"] = serializers.ChoiceField(
            choices=LeadSource.choices,
            default=LeadSource.INSTAGRAM,
        )
        return fields


class LeadFilterSerializer(serializers.Serializer[dict[str, Any]]):
    branch_id = serializers.UUIDField(required=False)
    status = serializers.ChoiceField(choices=LeadStatus.choices, required=False)
    search = serializers.CharField(required=False, allow_blank=True)


class LeadConvertSerializer(serializers.Serializer[dict[str, Any]]):
    group_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    discount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.00"),
        default=Decimal("0.00"),
    )
    discount_note = serializers.CharField(required=False, allow_blank=True, default="")
    start_date = serializers.DateField(required=False, allow_null=True, default=None)
