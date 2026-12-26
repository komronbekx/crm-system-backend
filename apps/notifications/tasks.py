from datetime import timedelta
from decimal import Decimal

from celery import shared_task
from django.db.models import Q, Sum
from django.utils import timezone

from apps.academics.models import Student
from apps.attendance.models import Lesson
from apps.finance.models import Charge, Payment, PaymentStatus
from apps.notifications.models import Notification, NotificationType
from apps.notifications.services import notify_user
from apps.notifications.services.telegram_parent_service import TelegramParentService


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
def send_absence_telegram_task(lesson_id: str, student_ids: list[str]) -> int:
    """Sababsiz kelmagan o'quvchilarning ota-onasiga Telegram xabar yuboradi."""
    service = TelegramParentService()
    if not service.is_configured or not student_ids:
        return 0

    lesson = (
        Lesson.objects.select_related("group", "center")
        .filter(id=lesson_id)
        .first()
    )
    if lesson is None:
        return 0

    students = Student.objects.filter(
        id__in=student_ids,
        center_id=lesson.center_id,
        telegram_chat_id__isnull=False,
    ).only("id", "full_name", "telegram_chat_id")

    sent_count = 0
    for student in students:
        if student.telegram_chat_id is None:
            continue
        ok = service.send_absence_alert(
            chat_id=student.telegram_chat_id,
            student_name=student.full_name,
            group_title=lesson.group.title,
            lesson_date=str(lesson.lesson_date),
            start_time=lesson.start_time.strftime("%H:%M"),
            center_name=lesson.center.name,
        )
        if ok:
            sent_count += 1
    return sent_count


@shared_task
def send_payment_receipt_telegram_task(payment_id: str) -> bool:
    """Yangi to'lov bo'yicha ota-onaga elektron chek yuboradi."""
    service = TelegramParentService()
    if not service.is_configured:
        return False

    payment = (
        Payment.objects.select_related(
            "enrollment__student",
            "enrollment__group",
            "center",
        )
        .filter(id=payment_id, status=PaymentStatus.ACTIVE)
        .first()
    )
    if payment is None:
        return False

    student = payment.enrollment.student
    if student.telegram_chat_id is None:
        return False

    total_charged: Decimal = Charge.objects.filter(
        enrollment__student_id=student.id,
        center_id=payment.center_id,
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
    total_paid: Decimal = Payment.objects.filter(
        enrollment__student_id=student.id,
        center_id=payment.center_id,
        status=PaymentStatus.ACTIVE,
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
    remaining_debt = max(Decimal("0"), total_charged - total_paid)

    return service.send_payment_receipt(
        chat_id=student.telegram_chat_id,
        student_name=student.full_name,
        group_title=payment.enrollment.group.title,
        amount=payment.amount,
        payment_type_label=payment.get_payment_type_display(),
        payment_date=str(payment.payment_date),
        center_name=payment.center.name,
        remaining_debt=remaining_debt,
    )


@shared_task
def send_daily_debt_reminders() -> int:
    """Qarzdor o'quvchilarga kuniga bir marta avtomatik to'lov eslatmasi yuboradi."""
    now = timezone.now()
    today = timezone.localdate()
    telegram_service = TelegramParentService()

    students = (
        Student.objects.select_related("center")
        .filter(Q(user_id__isnull=False) | Q(telegram_chat_id__isnull=False))
        .only(
            "id",
            "center_id",
            "center__name",
            "user_id",
            "full_name",
            "telegram_chat_id",
            "last_debt_reminder_at",
        )
    )

    sent_count = 0
    for student in students:
        total_charged: Decimal = Charge.objects.filter(
            enrollment__student_id=student.id,
            center_id=student.center_id,
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
        total_paid: Decimal = Payment.objects.filter(
            enrollment__student_id=student.id,
            center_id=student.center_id,
            status=PaymentStatus.ACTIVE,
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
        debt = total_charged - total_paid
        if debt <= 0:
            continue

        # 1) Ilova ichidagi bildirishnoma
        if student.user_id is not None:
            already_sent_today = Notification.objects.filter(
                user_id=student.user_id,
                center_id=student.center_id,
                notification_type=NotificationType.DEBT,
                created_at__date=today,
            ).exists()
            if not already_sent_today:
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

        # 2) Ota-ona Telegram eslatmasi
        already_sent_telegram_today = (
            student.last_debt_reminder_at is not None
            and timezone.localtime(student.last_debt_reminder_at).date() == today
        )
        if (
            telegram_service.is_configured
            and student.telegram_chat_id is not None
            and not already_sent_telegram_today
        ):
            ok = telegram_service.send_debt_reminder(
                chat_id=student.telegram_chat_id,
                student_name=student.full_name,
                total_debt=debt,
                center_name=student.center.name,
            )
            if ok:
                student.last_debt_reminder_at = now
                student.save(update_fields=["last_debt_reminder_at"])
                sent_count += 1

    return sent_count
