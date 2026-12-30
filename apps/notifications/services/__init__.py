from collections.abc import Iterable
from uuid import UUID

from apps.notifications.containers import get_notification_service
from apps.notifications.models import Notification, NotificationType
from apps.notifications.services.notification import NotificationService
from apps.users.models import CustomUser, UserRole


def notify_user(
    *,
    center_id: UUID,
    user_id: UUID,
    title: str,
    message: str = "",
    notification_type: str = NotificationType.SYSTEM,
    link: str = "",
) -> Notification:
    return get_notification_service().notify_user(
        center_id=center_id,
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        link=link,
    )


def notify_roles(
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
    return get_notification_service().notify_roles(
        center_id=center_id,
        roles=roles,
        title=title,
        message=message,
        notification_type=notification_type,
        link=link,
        branch_id=branch_id,
        exclude_user_id=exclude_user_id,
    )


def send_manual_notification(
    *,
    actor: CustomUser,
    target: str,
    title: str,
    message: str,
    notification_type: str = NotificationType.SYSTEM,
    student_id: UUID | None = None,
    group_id: UUID | None = None,
) -> dict[str, int]:
    return get_notification_service().send_manual(
        actor=actor,
        target=target,
        title=title,
        message=message,
        notification_type=notification_type,
        student_id=student_id,
        group_id=group_id,
    )


def mark_notification_read(*, user: CustomUser, notification_id: UUID) -> bool:
    return get_notification_service().mark_read(
        user=user, notification_id=notification_id
    )


def mark_all_notifications_read(*, user: CustomUser) -> int:
    return get_notification_service().mark_all_read(user=user)


__all__ = [
    "NotificationService",
    "mark_all_notifications_read",
    "mark_notification_read",
    "notify_roles",
    "notify_user",
    "send_manual_notification",
]
