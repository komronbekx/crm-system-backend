import uuid
from datetime import datetime
from typing import Any

from django.db import connection, models, transaction
from django.db.models.query import QuerySet
from django.db.utils import DatabaseError, OperationalError

from apps.academics.models import Course, Enrollment, Group, Student
from apps.attendance.models.attendance import Attendance
from apps.attendance.models.lesson import Lesson
from apps.branches.models import Branch
from apps.finance.models import Charge, Payment
from apps.leads.models import Lead
from apps.notifications.models import Notification
from apps.users.models import Center, CustomUser


class HealthRepository:
    def check_database(self) -> bool:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1;")
            return True
        except (OperationalError, DatabaseError):
            return False


class DemoCleanupRepository:
    def get_expired_demo_center_ids(self, *, cutoff: datetime) -> list[uuid.UUID]:
        return list(
            Center.objects.filter(
                is_demo=True,
                created_at__lt=cutoff,
            ).values_list("id", flat=True)
        )

    def delete_centers_with_related(self, center_ids: list[uuid.UUID]) -> int:
        if not center_ids:
            return 0
        with transaction.atomic():
            Notification.objects.filter(center_id__in=center_ids).delete()
            Attendance.objects.filter(center_id__in=center_ids).delete()
            Lesson.objects.filter(center_id__in=center_ids).delete()
            Payment.objects.filter(center_id__in=center_ids).delete()
            Charge.objects.filter(center_id__in=center_ids).delete()
            Enrollment.objects.filter(center_id__in=center_ids).delete()
            Lead.objects.filter(center_id__in=center_ids).delete()
            Student.objects.filter(center_id__in=center_ids).delete()
            Group.objects.filter(center_id__in=center_ids).delete()
            Course.objects.filter(center_id__in=center_ids).delete()
            CustomUser.objects.filter(center_id__in=center_ids).delete()
            Branch.objects.filter(center_id__in=center_ids).delete()
            deleted_count, _ = Center.objects.filter(id__in=center_ids).delete()
        return deleted_count


class BaseRepository[T: models.Model]:
    model: type[T]

    def get_by_id(self, id: uuid.UUID) -> T | None:
        return self.model._default_manager.filter(id=id).first()

    def list_all(self) -> QuerySet[T]:
        return self.model._default_manager.all()

    def create(self, **kwargs: Any) -> T:
        return self.model._default_manager.create(**kwargs)

    def update(self, instance: T, **kwargs: Any) -> T:
        for attr, value in kwargs.items():
            setattr(instance, attr, value)
        instance.save(update_fields=list(kwargs.keys()) + ["updated_at"])
        return instance

    def delete(self, instance: T) -> None:
        instance.delete()
