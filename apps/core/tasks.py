from datetime import timedelta

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from apps.academics.models import Course, Enrollment, Group, Student
from apps.attendance.models.attendance import Attendance
from apps.attendance.models.lesson import Lesson
from apps.branches.models import Branch
from apps.finance.models import Charge, Payment
from apps.leads.models import Lead
from apps.notifications.models import Notification
from apps.users.models import Center, CustomUser


@shared_task
def cleanup_expired_demo_centers(hours: int = 24) -> int:
    """Muddati o'tgan vaqtinchalik demo markazlarni bog'liq ma'lumotlari bilan o'chiradi."""
    cutoff = timezone.now() - timedelta(hours=hours)
    expired_ids = list(
        Center.objects.filter(
            is_demo=True,
            created_at__lt=cutoff,
        ).values_list("id", flat=True)
    )
    if not expired_ids:
        return 0

    with transaction.atomic():
        Notification.objects.filter(center_id__in=expired_ids).delete()
        Attendance.objects.filter(center_id__in=expired_ids).delete()
        Lesson.objects.filter(center_id__in=expired_ids).delete()
        Payment.objects.filter(center_id__in=expired_ids).delete()
        Charge.objects.filter(center_id__in=expired_ids).delete()
        Enrollment.objects.filter(center_id__in=expired_ids).delete()
        Lead.objects.filter(center_id__in=expired_ids).delete()
        Student.objects.filter(center_id__in=expired_ids).delete()
        Group.objects.filter(center_id__in=expired_ids).delete()
        Course.objects.filter(center_id__in=expired_ids).delete()
        CustomUser.objects.filter(center_id__in=expired_ids).delete()
        Branch.objects.filter(center_id__in=expired_ids).delete()
        deleted_count, _ = Center.objects.filter(id__in=expired_ids).delete()

    return deleted_count
