from rest_framework import serializers

from apps.finance.models.expense import Expense, ExpenseCategory


class ExpenseReadSerializer(serializers.ModelSerializer[Expense]):
    category_label = serializers.CharField(
        source="get_category_display",
        read_only=True,
    )
    branch_id = serializers.UUIDField(read_only=True, allow_null=True)
    branch_name = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Expense
        fields = (
            "id",
            "title",
            "category",
            "category_label",
            "amount",
            "expense_date",
            "note",
            "branch_id",
            "branch_name",
            "created_by_name",
            "created_at",
        )

    def get_branch_name(self, obj: Expense) -> str | None:
        return obj.branch.name if obj.branch else None

    def get_created_by_name(self, obj: Expense) -> str | None:
        return obj.created_by.full_name if obj.created_by else None


class ExpenseCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=160)
    category = serializers.ChoiceField(choices=ExpenseCategory.choices)
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=1)
    expense_date = serializers.DateField()
    note = serializers.CharField(required=False, allow_blank=True, default="")
    branch_id = serializers.UUIDField(required=False, allow_null=True)
