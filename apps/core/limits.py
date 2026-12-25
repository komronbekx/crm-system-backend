from typing import Literal

from rest_framework.exceptions import PermissionDenied

from apps.academics.models import Student
from apps.branches.models import Branch
from apps.users.models import Center, CustomUser

LimitResource = Literal["branches", "students", "staff"]

_RESOURCE_LABELS: dict[LimitResource, str] = {
    "branches": "filial",
    "students": "o'quvchi",
    "staff": "xodim",
}


def ensure_center_limit(center: Center, resource: LimitResource) -> None:
    """Raise PermissionDenied if center subscription expired or plan limit is reached."""
    if center.is_subscription_expired:
        raise PermissionDenied(
            "Obuna muddati tugagan. Iltimos, tarifingizni yangilang."
        )

    limit = center.get_limit(resource)
    if limit is None:
        return

    if resource == "branches":
        current = Branch.objects.filter(center_id=center.id, is_active=True).count()
    elif resource == "students":
        current = Student.objects.filter(center_id=center.id).count()
    else:
        current = (
            CustomUser.objects.filter(center_id=center.id, is_active=True)
            .exclude(role="STUDENT")
            .count()
        )

    if current >= limit:
        label = _RESOURCE_LABELS[resource]
        raise PermissionDenied(
            f"{center.get_plan_display()} tarifida maksimum {limit} ta {label} "
            "qo'shish mumkin. Iltimos, yuqori tarifga o'ting."
        )
