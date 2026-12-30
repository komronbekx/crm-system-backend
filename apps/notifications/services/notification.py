from collections.abc import Iterable
from uuid import UUID

from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.notifications.models import (
    Notification,
    NotificationCampaign,
    NotificationType,
)
from apps.notifications.repositories.notification import NotificationRepository
from apps.users.models import CustomUser, UserRole

MANUAL_SEND_ROLES = (
    UserRole.DIRECTOR,
    UserRole.ADMIN,
    UserRole.ACCOUNTANT,
    UserRole.TEACHER,
)


class NotificationService:
    def __init__(self, repository: NotificationRepository) -> None:
        self._repository = repository

    def list_for_user(
        self, *, user: CustomUser, limit: int = 30
    ) -> tuple[int, list[Notification]]:
        unread_count = self._repository.count_unread(user=user)
        items = self._repository.list_for_user(user=user, limit=limit)
        return unread_count, items

    def get_unread_count(self, *, user: CustomUser) -> int:
        return self._repository.count_unread(user=user)

    def list_campaigns(
        self, *, actor: CustomUser, limit: int = 50
    ) -> list[NotificationCampaign]:
        if actor.role == UserRole.STUDENT:
            raise PermissionDenied("Bu bo'lim faqat xodimlar uchun.")
        if actor.center_id is None:
            return []
        created_by = actor if actor.role == UserRole.TEACHER else None
        return self._repository.list_campaigns(
            center_id=actor.center_id,
            created_by=created_by,
            limit=limit,
        )

    def notify_user(
        self,
        *,
        center_id: UUID,
        user_id: UUID,
        title: str,
        message: str = "",
        notification_type: str = NotificationType.SYSTEM,
        link: str = "",
    ) -> Notification:
        return self._repository.create(
            center_id=center_id,
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type,
            link=link,
        )

    def notify_roles(
        self,
        *,
        center_id: UUID,
        roles: Iterable[UserRole],
        title: str,
        message: str = "",
        notification_type: str = NotificationType.SYSTEM,
        link: str = "",
        branch_id: UUID | None = None,
        exclude_user_id: UUID | None = None,
    ) -> int:
        user_ids = self._repository.get_role_user_ids(
            center_id=center_id,
            roles=roles,
            branch_id=branch_id,
            exclude_user_id=exclude_user_id,
        )
        self._repository.bulk_create_for_users(
            center_id=center_id,
            user_ids=user_ids,
            title=title,
            message=message,
            notification_type=notification_type,
            link=link,
        )
        return len(user_ids)

    def send_manual(
        self,
        *,
        actor: CustomUser,
        target: str,
        title: str,
        message: str,
        notification_type: str = NotificationType.SYSTEM,
        student_id: UUID | None = None,
        group_id: UUID | None = None,
    ) -> dict[str, int]:
        if actor.role not in MANUAL_SEND_ROLES:
            raise PermissionDenied("Sizda xabar yuborish huquqi yo'q.")
        if actor.center_id is None:
            raise PermissionDenied("Foydalanuvchi markazga biriktirilmagan.")

        center_id = actor.center_id
        clean_title = title.strip()
        clean_message = message.strip()
        target_label = "Barcha o'quvchilar"

        if target == "student":
            if student_id is None:
                raise ValidationError({"student_id": "O'quvchi tanlanishi shart."})
            student = self._repository.get_accessible_student(
                actor=actor, center_id=center_id, student_id=student_id
            )
            if student is None:
                raise ValidationError({"student_id": "O'quvchi topilmadi."})
            target_label = student.full_name
            if student.user_id is None:
                sent_count, skipped_count = 0, 1
            else:
                self.notify_user(
                    center_id=center_id,
                    user_id=student.user_id,
                    title=clean_title,
                    message=clean_message,
                    notification_type=notification_type,
                    link="/my-profile",
                )
                sent_count, skipped_count = 1, 0
        else:
            if target == "group":
                if group_id is None:
                    raise ValidationError({"group_id": "Guruh tanlanishi shart."})
                group = self._repository.get_accessible_group(
                    actor=actor, center_id=center_id, group_id=group_id
                )
                if group is None:
                    raise ValidationError({"group_id": "Guruh topilmadi."})
                target_label = group.title
                students = self._repository.get_group_student_user_ids(
                    center_id=center_id, group_id=group.id
                )
            else:
                if actor.role == UserRole.TEACHER:
                    target_label = "Mening o'quvchilarim"
                students = self._repository.get_all_student_user_ids(
                    actor=actor, center_id=center_id
                )

            user_ids = list({uid for uid in students if uid is not None})
            skipped_count = sum(1 for uid in students if uid is None)
            sent_count = len(user_ids)
            self._repository.bulk_create_for_users(
                center_id=center_id,
                user_ids=user_ids,
                title=clean_title,
                message=clean_message,
                notification_type=notification_type,
                link="/my-profile",
            )

        self._repository.create_campaign(
            center_id=center_id,
            created_by=actor,
            target=target,
            target_label=target_label,
            notification_type=notification_type,
            title=clean_title,
            message=clean_message,
            sent_count=sent_count,
            skipped_count=skipped_count,
        )
        return {
            "sent_count": sent_count,
            "skipped_no_account_count": skipped_count,
        }

    def mark_read(self, *, user: CustomUser, notification_id: UUID) -> bool:
        if not self._repository.exists_for_user(
            user=user, notification_id=notification_id
        ):
            raise NotFound("Bildirishnoma topilmadi.")
        return self._repository.mark_read(user=user, notification_id=notification_id)

    def mark_all_read(self, *, user: CustomUser) -> int:
        return self._repository.mark_all_read(user=user)
