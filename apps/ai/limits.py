from datetime import datetime

from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from apps.ai.models import AIRequestType, AIUsageLog
from apps.users.models import Center, CustomUser


def _get_month_start() -> datetime:
    now = timezone.now()
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def get_monthly_ai_usage(center: Center) -> int:
    return AIUsageLog.objects.filter(
        center=center,
        created_at__gte=_get_month_start(),
    ).count()


def ensure_ai_limit(center: Center) -> None:
    if center.is_subscription_expired:
        raise PermissionDenied(
            "Obuna muddati tugagan. AI funksiyalaridan foydalanish uchun tarifni "
            "yangilang.",
        )

    limit = center.get_limit("ai_requests")
    if limit is None:
        return

    if limit == 0:
        raise PermissionDenied(
            "Bu tarifda AI yordamchi mavjud emas. Pro yoki Business tarifiga o'ting.",
        )

    used = get_monthly_ai_usage(center)
    if used >= limit:
        raise PermissionDenied(
            f"Oylik AI so'rovlar limiti tugadi ({used}/{limit}). Tarifni oshiring.",
        )


def record_ai_usage(
    center: Center,
    user: CustomUser | None,
    request_type: AIRequestType,
) -> None:
    AIUsageLog.objects.create(
        center=center,
        user=user,
        request_type=request_type,
    )
