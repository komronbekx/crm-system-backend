from datetime import timedelta
from decimal import Decimal

from celery import shared_task
from django.db.models import Sum
from django.utils import timezone

from apps.academics.models import Student
from apps.finance.models import Charge, Payment, PaymentStatus
from apps.notifications.models import Notification, NotificationType
from apps.notifications.services import notify_user


@shared_task
def cleanup_old_read_notifications(days: int = 30) -> int:
    """Eski o'qilgan bildirishnomalarni bazadan tozalaydi."""
    cutoff = timezone.now() - timedelta(days=days)
    deleted_count, _ = Notification.objects.filter(
        is_read=True,
        created_at__lt=cutoff,
    ).delete()
    return deleted_count


@shared_task
def send_daily_debt_reminders() -> int:
    """Qarzdor o'quvchilarga kuniga bir marta avtomatik to'lov eslatmasi yuboradi."""
    today = timezone.localdate()
    students = Student.objects.filter(user_id__isnull=False).only(
        "id",
        "center_id",
        "user_id",
        "full_name",
    )

    sent_count = 0
    for student in students:
        if student.user_id is None:
            continue

        total_charged: Decimal = (
            Charge.objects.filter(
                enrollment__student_id=student.id,
                center_id=student.center_id,
            ).aggregate(total=Sum("amount"))["total"]
            or Decimal("0")
        )
        total_paid: Decimal = (
            Payment.objects.filter(
                enrollment__student_id=student.id,
                center_id=student.center_id,
                status=PaymentStatus.ACTIVE,
            ).aggregate(total=Sum("amount"))["total"]
            or Decimal("0")
        )
        debt = total_charged - total_paid
        if debt <= 0:
            continue

        already_sent_today = Notification.objects.filter(
            user_id=student.user_id,
            center_id=student.center_id,
            notification_type=NotificationType.DEBT,
            created_at__date=today,
        ).exists()
        if already_sent_today:
            continue

        formatted_debt = f"{int(debt):,}".replace(",", " ")
        notify_user(
            center_id=student.center_id,
            user_id=student.user_id,
            title="To'lov eslatmasi",
            message=(
                f"Hurmatli {student.full_name}, sizda {formatted_debt} so'm "
                "qarzdorlik mavjud. Iltimos, to'lovni o'z vaqtida amalga oshiring."
            ),
            notification_type=NotificationType.DEBT,
            link="/my-profile",
        )
        sent_count += 1

    return sent_count
