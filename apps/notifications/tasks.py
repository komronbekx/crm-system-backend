from datetime import timedelta
from decimal import Decimal

from celery import shared_task
from django.utils import timezone

from apps.notifications.models import NotificationType
from apps.notifications.repositories.tasks import NotificationTaskRepository
from apps.notifications.services import notify_user
from apps.notifications.services.telegram_parent_service import TelegramParentService


@shared_task
def cleanup_old_read_notifications(days: int = 30) -> int:
    """Eski o'qilgan bildirishnomalarni bazadan tozalaydi."""
    cutoff = timezone.now() - timedelta(days=days)
    return NotificationTaskRepository().delete_old_read(cutoff)


@shared_task
def send_absence_telegram_task(lesson_id: str, student_ids: list[str]) -> int:
    """Sababsiz kelmagan o'quvchilarning ota-onasiga Telegram xabar yuboradi."""
    service = TelegramParentService()
    if not service.is_configured or not student_ids:
        return 0

    repo = NotificationTaskRepository()
    lesson = repo.get_lesson_with_relations(lesson_id)
    if lesson is None:
        return 0

    students = repo.get_telegram_students(
        center_id=lesson.center_id,
        student_ids=student_ids,
    )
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

    repo = NotificationTaskRepository()
    payment = repo.get_active_payment_with_relations(payment_id)
    if payment is None:
        return False

    student = payment.enrollment.student
    if student.telegram_chat_id is None:
        return False

    debt = repo.get_student_debt(student_id=student.id, center_id=payment.center_id)
    return service.send_payment_receipt(
        chat_id=student.telegram_chat_id,
        student_name=student.full_name,
        group_title=payment.enrollment.group.title,
        amount=payment.amount,
        payment_type_label=payment.get_payment_type_display(),
        payment_date=str(payment.payment_date),
        center_name=payment.center.name,
        remaining_debt=max(Decimal("0"), debt),
    )


@shared_task
def send_daily_debt_reminders() -> int:
    """Qarzdor o'quvchilarga kuniga bir marta avtomatik to'lov eslatmasi yuboradi."""
    now = timezone.now()
    today = timezone.localdate()
    repo = NotificationTaskRepository()
    telegram_service = TelegramParentService()

    sent_count = 0
    for student in repo.list_debt_reminder_candidates():
        debt = repo.get_student_debt(
            student_id=student.id,
            center_id=student.center_id,
        )
        if debt <= 0:
            continue

        if student.user_id is not None and not repo.has_debt_notification_today(
            user_id=student.user_id,
            center_id=student.center_id,
            today=today,
        ):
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

        already_sent_tg = (
            student.last_debt_reminder_at is not None
            and timezone.localtime(student.last_debt_reminder_at).date() == today
        )
        if (
            telegram_service.is_configured
            and student.telegram_chat_id is not None
            and not already_sent_tg
        ):
            ok = telegram_service.send_debt_reminder(
                chat_id=student.telegram_chat_id,
                student_name=student.full_name,
                total_debt=debt,
                center_name=student.center.name,
            )
            if ok:
                repo.mark_debt_reminder_sent(student=student, sent_at=now)
                sent_count += 1

    return sent_count


@shared_task
def send_subscription_expiry_reminders(days_before: int = 3) -> int:
    """Obuna tugashidan bir necha kun oldin direktorlarga eslatma yuboradi."""
    today = timezone.localdate()
    target_date = today + timedelta(days=days_before)
    title = "Obuna muddati tugamoqda"
    repo = NotificationTaskRepository()

    sent_count = 0
    for center in repo.list_expiring_centers(target_date=target_date):
        plan_label = center.get_plan_display()
        message = (
            f"«{center.name}» markazining {plan_label} tarifi "
            f"{center.subscription_ends_at} sanasida tugaydi ({days_before} kun qoldi). "
            "Tizim uzilishsiz ishlashi uchun obunani uzaytiring."
        )
        for director in repo.list_center_directors(center_id=center.id):
            if repo.has_subscription_notification_today(
                user_id=director.id,
                center_id=center.id,
                title=title,
                today=today,
            ):
                continue
            notify_user(
                center_id=center.id,
                user_id=director.id,
                title=title,
                message=message,
                notification_type=NotificationType.SYSTEM,
                link="/settings",
            )
            sent_count += 1

    return sent_count
