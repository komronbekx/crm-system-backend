from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.core.repositories import DemoCleanupRepository


@shared_task
def cleanup_expired_demo_centers(hours: int = 24) -> int:
    """Muddati o'tgan vaqtinchalik demo markazlarni bog'liq ma'lumotlari bilan o'chiradi."""
    repo = DemoCleanupRepository()
    cutoff = timezone.now() - timedelta(hours=hours)
    expired_ids = repo.get_expired_demo_center_ids(cutoff=cutoff)
    return repo.delete_centers_with_related(expired_ids)
