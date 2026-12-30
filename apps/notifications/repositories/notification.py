from collections.abc import Iterable
from uuid import UUID

from django.db.models import Q

from apps.academics.models import Enrollment, EnrollmentStatus, Group, Student
from apps.notifications.models import (
    Notification,
    NotificationCampaign,
    NotificationType,
)
from apps.users.models import CustomUser, UserRole


class NotificationRepository:
    def create(
        self,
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

    def bulk_create_for_users(
        self,
        *,
        center_id: UUID,
        user_ids: list[UUID],
        title: str,
        message: str,
        notification_type: str,
        link: str,
    ) -> None:
        if not user_ids:
            return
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

    def list_for_user(self, *, user: CustomUser, limit: int = 30) -> list[Notification]:
        return list(Notification.objects.filter(user=user)[:limit])

    def count_unread(self, *, user: CustomUser) -> int:
        return Notification.objects.filter(user=user, is_read=False).count()

    def exists_for_user(self, *, user: CustomUser, notification_id: UUID) -> bool:
        return Notification.objects.filter(id=notification_id, user=user).exists()

    def get_role_user_ids(
        self,
        *,
        center_id: UUID,
        roles: Iterable[UserRole],
        branch_id: UUID | None = None,
        exclude_user_id: UUID | None = None,
    ) -> list[UUID]:
        qs = CustomUser.objects.filter(
            center_id=center_id,
            role__in=list(roles),
            is_active=True,
        )
        if branch_id is not None:
            qs = qs.filter(Q(branch_id=branch_id) | Q(role=UserRole.DIRECTOR))
        if exclude_user_id is not None:
            qs = qs.exclude(id=exclude_user_id)
        return list(qs.values_list("id", flat=True))

    def get_accessible_student(
        self,
        *,
        actor: CustomUser,
        center_id: UUID,
        student_id: UUID,
    ) -> Student | None:
        qs = Student.objects.filter(id=student_id, center_id=center_id)
        if actor.role == UserRole.TEACHER:
            qs = qs.filter(enrollments__group__teacher_id=actor.id).distinct()
        elif actor.role != UserRole.DIRECTOR and actor.branch_id is not None:
            qs = qs.filter(branch_id=actor.branch_id)
        return qs.first()

    def get_accessible_group(
        self,
        *,
        actor: CustomUser,
        center_id: UUID,
        group_id: UUID,
    ) -> Group | None:
        qs = Group.objects.filter(id=group_id, center_id=center_id)
        if actor.role == UserRole.TEACHER:
            qs = qs.filter(teacher_id=actor.id)
        elif actor.role != UserRole.DIRECTOR and actor.branch_id is not None:
            qs = qs.filter(branch_id=actor.branch_id)
        return qs.first()

    def get_group_student_user_ids(
        self,
        *,
        center_id: UUID,
        group_id: UUID,
    ) -> list[UUID | None]:
        return list(
            Student.objects.filter(
                center_id=center_id,
                enrollments__group_id=group_id,
                enrollments__status=EnrollmentStatus.ACTIVE,
            )
            .distinct()
            .values_list("user_id", flat=True)
        )

    def get_all_student_user_ids(
        self,
        *,
        actor: CustomUser,
        center_id: UUID,
    ) -> list[UUID | None]:
        if actor.role == UserRole.TEACHER:
            active_ids = Enrollment.objects.filter(
                center_id=center_id,
                group__teacher_id=actor.id,
                status=EnrollmentStatus.ACTIVE,
            ).values_list("student_id", flat=True)
            qs = Student.objects.filter(id__in=active_ids, center_id=center_id)
        else:
            qs = Student.objects.filter(center_id=center_id)
            if actor.role != UserRole.DIRECTOR and actor.branch_id is not None:
                qs = qs.filter(branch_id=actor.branch_id)
        return list(qs.values_list("user_id", flat=True))

    def create_campaign(
        self,
        *,
        center_id: UUID,
        created_by: CustomUser,
        target: str,
        target_label: str,
        notification_type: str,
        title: str,
        message: str,
        sent_count: int,
        skipped_count: int,
    ) -> NotificationCampaign:
        return NotificationCampaign.objects.create(
            center_id=center_id,
            created_by=created_by,
            target=target,
            target_label=target_label,
            notification_type=notification_type,
            title=title,
            message=message,
            sent_count=sent_count,
            skipped_count=skipped_count,
        )

    def list_campaigns(
        self,
        *,
        center_id: UUID,
        created_by: CustomUser | None = None,
        limit: int = 50,
    ) -> list[NotificationCampaign]:
        qs = NotificationCampaign.objects.filter(
            center_id=center_id,
        ).select_related("created_by")
        if created_by is not None:
            qs = qs.filter(created_by=created_by)
        return list(qs[:limit])

    def mark_read(self, *, user: CustomUser, notification_id: UUID) -> bool:
        updated = Notification.objects.filter(
            id=notification_id,
            user=user,
            is_read=False,
        ).update(is_read=True)
        return updated > 0

    def mark_all_read(self, *, user: CustomUser) -> int:
        return Notification.objects.filter(user=user, is_read=False).update(
            is_read=True
        )
