from collections.abc import Iterable
from uuid import UUID

from django.db.models import Q
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.academics.models import Enrollment, EnrollmentStatus, Group, Student
from apps.notifications.models import (
    Notification,
    NotificationCampaign,
    NotificationType,
)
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
    return Notification.objects.create(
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
    qs = CustomUser.objects.filter(
        center_id=center_id,
        role__in=list(roles),
        is_active=True,
    )
    if branch_id is not None:
        qs = qs.filter(Q(branch_id=branch_id) | Q(role=UserRole.DIRECTOR))
    if exclude_user_id is not None:
        qs = qs.exclude(id=exclude_user_id)

    user_ids = list(qs.values_list("id", flat=True))
    if not user_ids:
        return 0

    Notification.objects.bulk_create(
        [
            Notification(
                center_id=center_id,
                user_id=uid,
                title=title,
                message=message,
                notification_type=notification_type,
                link=link,
            )
            for uid in user_ids
        ]
    )
    return len(user_ids)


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
    if actor.role not in (
        UserRole.DIRECTOR,
        UserRole.ADMIN,
        UserRole.ACCOUNTANT,
        UserRole.TEACHER,
    ):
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
        qs = Student.objects.filter(id=student_id, center_id=center_id)
        if actor.role == UserRole.TEACHER:
            qs = qs.filter(enrollments__group__teacher_id=actor.id).distinct()
        elif actor.role != UserRole.DIRECTOR and actor.branch_id is not None:
            qs = qs.filter(branch_id=actor.branch_id)
        student = qs.first()
        if student is None:
            raise ValidationError({"student_id": "O'quvchi topilmadi."})
        target_label = student.full_name
        if student.user_id is None:
            sent_count = 0
            skipped_count = 1
        else:
            notify_user(
                center_id=center_id,
                user_id=student.user_id,
                title=clean_title,
                message=clean_message,
                notification_type=notification_type,
                link="/my-profile",
            )
            sent_count = 1
            skipped_count = 0
    else:
        if target == "group":
            if group_id is None:
                raise ValidationError({"group_id": "Guruh tanlanishi shart."})
            group_qs = Group.objects.filter(id=group_id, center_id=center_id)
            if actor.role == UserRole.TEACHER:
                group_qs = group_qs.filter(teacher_id=actor.id)
            elif actor.role != UserRole.DIRECTOR and actor.branch_id is not None:
                group_qs = group_qs.filter(branch_id=actor.branch_id)
            group = group_qs.first()
            if group is None:
                raise ValidationError({"group_id": "Guruh topilmadi."})
            target_label = group.title
            students = list(
                Student.objects.filter(
                    center_id=center_id,
                    enrollments__group_id=group.id,
                    enrollments__status=EnrollmentStatus.ACTIVE,
                )
                .distinct()
                .values_list("user_id", flat=True)
            )
        else:
            if actor.role == UserRole.TEACHER:
                active_student_ids = Enrollment.objects.filter(
                    center_id=center_id,
                    group__teacher_id=actor.id,
                    status=EnrollmentStatus.ACTIVE,
                ).values_list("student_id", flat=True)
                students_qs = Student.objects.filter(
                    id__in=active_student_ids,
                    center_id=center_id,
                )
                target_label = "Mening o'quvchilarim"
            else:
                students_qs = Student.objects.filter(center_id=center_id)
                if actor.role != UserRole.DIRECTOR and actor.branch_id is not None:
                    students_qs = students_qs.filter(branch_id=actor.branch_id)
            students = list(students_qs.values_list("user_id", flat=True))

        user_ids = list({uid for uid in students if uid is not None})
        skipped_count = sum(1 for uid in students if uid is None)
        sent_count = len(user_ids)

        if user_ids:
            Notification.objects.bulk_create(
                [
                    Notification(
                        center_id=center_id,
                        user_id=uid,
                        title=clean_title,
                        message=clean_message,
                        notification_type=notification_type,
                        link="/my-profile",
                    )
                    for uid in user_ids
                ]
            )

    NotificationCampaign.objects.create(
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


def mark_notification_read(*, user: CustomUser, notification_id: UUID) -> bool:
    updated = Notification.objects.filter(
        id=notification_id,
        user=user,
        is_read=False,
    ).update(is_read=True)
    return updated > 0


def mark_all_notifications_read(*, user: CustomUser) -> int:
    return Notification.objects.filter(user=user, is_read=False).update(is_read=True)
