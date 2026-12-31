from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from django.db.models import Q, QuerySet, Sum

from apps.academics.models import Student
from apps.attendance.models import Lesson
from apps.finance.models import Charge, Payment, PaymentStatus
from apps.notifications.models import Notification, NotificationType
from apps.users.models import Center, CustomUser, UserRole


class NotificationTaskRepository:
    def delete_old_read(self, cutoff: datetime) -> int:
        deleted_count, _ = Notification.objects.filter(
            is_read=True,
            created_at__lt=cutoff,
        ).delete()
        return deleted_count

    def get_lesson_with_relations(self, lesson_id: str) -> Lesson | None:
        return (
            Lesson.objects.select_related("group", "center")
            .filter(id=lesson_id)
            .first()
        )

    def get_telegram_students(
        self,
        *,
        center_id: UUID,
        student_ids: list[str],
    ) -> QuerySet[Student]:
        return Student.objects.filter(
            id__in=student_ids,
            center_id=center_id,
            telegram_chat_id__isnull=False,
        ).only("id", "full_name", "telegram_chat_id")

    def get_active_payment_with_relations(self, payment_id: str) -> Payment | None:
        return (
            Payment.objects.select_related(
                "enrollment__student",
                "enrollment__group",
                "center",
            )
            .filter(id=payment_id, status=PaymentStatus.ACTIVE)
            .first()
        )

    def get_student_debt(self, *, student_id: UUID, center_id: UUID) -> Decimal:
        charged: Decimal = Charge.objects.filter(
            enrollment__student_id=student_id,
            center_id=center_id,
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
        paid: Decimal = Payment.objects.filter(
            enrollment__student_id=student_id,
            center_id=center_id,
            status=PaymentStatus.ACTIVE,
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
        return charged - paid

    def list_debt_reminder_candidates(self) -> QuerySet[Student]:
        return (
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

    def has_debt_notification_today(
        self,
        *,
        user_id: UUID,
        center_id: UUID,
        today: date,
    ) -> bool:
        return Notification.objects.filter(
            user_id=user_id,
            center_id=center_id,
            notification_type=NotificationType.DEBT,
            created_at__date=today,
        ).exists()

    def mark_debt_reminder_sent(self, *, student: Student, sent_at: datetime) -> None:
        student.last_debt_reminder_at = sent_at
        student.save(update_fields=["last_debt_reminder_at"])

    def list_expiring_centers(self, *, target_date: date) -> QuerySet[Center]:
        return Center.objects.filter(
            is_active=True,
            is_demo=False,
            subscription_ends_at=target_date,
        ).only("id", "name", "plan", "subscription_ends_at")

    def list_center_directors(self, *, center_id: UUID) -> QuerySet[CustomUser]:
        return CustomUser.objects.filter(
            center_id=center_id,
            role=UserRole.DIRECTOR,
            is_active=True,
        ).only("id", "center_id")

    def has_subscription_notification_today(
        self,
        *,
        user_id: UUID,
        center_id: UUID,
        title: str,
        today: date,
    ) -> bool:
        return Notification.objects.filter(
            user_id=user_id,
            center_id=center_id,
            notification_type=NotificationType.SYSTEM,
            title=title,
            created_at__date=today,
        ).exists()
