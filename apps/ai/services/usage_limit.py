from datetime import datetime

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from apps.ai.models import AIRequestType
from apps.ai.repositories import AIUsageLogRepository
from apps.users.models import Center, CustomUser


class AIUsageLimitService:
    def __init__(self, repository: AIUsageLogRepository) -> None:
        self.repository = repository

    @staticmethod
    def _month_start() -> datetime:
        now = timezone.now()
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    def get_monthly_usage(self, center: Center) -> int:
        return self.repository.count_since(center=center, since=self._month_start())

    def ensure_limit(self, center: Center) -> None:
        if center.is_subscription_expired:
            raise PermissionDenied(
                "Obuna muddati tugagan. AI funksiyalaridan foydalanish uchun "
                "tarifni yangilang.",
            )
        limit = center.get_limit("ai_requests")
        if limit is None:
            return
        if limit == 0:
            raise PermissionDenied(
                "Bu tarifda AI yordamchi mavjud emas. Pro yoki Business tarifiga o'ting.",
            )
        used = self.get_monthly_usage(center)
        if used >= limit:
            raise PermissionDenied(
                f"Oylik AI so'rovlar limiti tugadi ({used}/{limit}). Tarifni oshiring.",
            )

    def record_usage(
        self,
        center: Center,
        user: CustomUser | None,
        request_type: AIRequestType,
    ) -> None:
        self.repository.create(center=center, user=user, request_type=request_type)

    def check_and_record_usage(
        self,
        center: Center,
        user: CustomUser | None,
        request_type: AIRequestType,
    ) -> None:
        """Atomically lock center, verify monthly AI limit, and record usage."""
        with transaction.atomic():
            locked_center = Center.objects.select_for_update().get(pk=center.pk)
            self.ensure_limit(locked_center)
            self.repository.create(
                center=locked_center,
                user=user,
                request_type=request_type,
            )
