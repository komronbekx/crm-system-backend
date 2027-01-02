from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db.models import QuerySet
from rest_framework.exceptions import NotFound, ValidationError

from apps.academics.models import Enrollment, EnrollmentStatus
from apps.academics.repositories import (
    EnrollmentRepository,
    GroupRepository,
    StudentRepository,
)
from apps.academics.services.common import require_center_id
from apps.branches.helpers import resolve_effective_branch_id
from apps.notifications.models import NotificationType
from apps.notifications.services import notify_user
from apps.users.models import CustomUser, UserRole


class EnrollmentService:
    def __init__(
        self,
        enrollment_repository: EnrollmentRepository,
        student_repository: StudentRepository,
        group_repository: GroupRepository,
    ) -> None:
        self._enrollment_repository = enrollment_repository
        self._student_repository = student_repository
        self._group_repository = group_repository

    def _validate_discount(self, *, discount: Decimal, course_price: Decimal) -> None:
        if discount < Decimal("0.00"):
            raise ValidationError({"discount": "Chegirma manfiy bo'lishi mumkin emas."})
        if discount > course_price:
            raise ValidationError(
                {"discount": "Chegirma kurs narxidan katta bo'lishi mumkin emas."}
            )

    def _validate_dates(self, *, start_date: date, end_date: date | None) -> None:
        if end_date is not None and end_date < start_date:
            raise ValidationError(
                {
                    "end_date": "Tugash sanasi boshlanish sanasidan oldin bo'lishi mumkin emas."
                }
            )

    def list_enrollments(
        self,
        *,
        actor: CustomUser,
        group_id: UUID | None = None,
        student_id: UUID | None = None,
        status: EnrollmentStatus | None = None,
        branch_id: UUID | None = None,
    ) -> QuerySet[Enrollment]:
        center_id = require_center_id(actor)
        teacher_id = actor.id if actor.role == UserRole.TEACHER else None
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=branch_id,
        )
        return self._enrollment_repository.list_by_center(
            center_id=center_id,
            teacher_id=teacher_id,
            group_id=group_id,
            student_id=student_id,
            status=status,
            branch_id=effective_branch_id,
        )

    def get_enrollment(self, *, actor: CustomUser, enrollment_id: UUID) -> Enrollment:
        center_id = require_center_id(actor)
        teacher_id = actor.id if actor.role == UserRole.TEACHER else None
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=None,
        )
        enrollment = self._enrollment_repository.get_by_id_in_center(
            enrollment_id=enrollment_id,
            center_id=center_id,
            teacher_id=teacher_id,
            branch_id=effective_branch_id,
        )
        if enrollment is None:
            raise NotFound("Yozilish topilmadi.")
        return enrollment

    def create_enrollment(
        self,
        *,
        actor: CustomUser,
        student_id: UUID,
        group_id: UUID,
        status: EnrollmentStatus,
        discount: Decimal,
        discount_note: str,
        start_date: date,
        end_date: date | None,
    ) -> Enrollment:
        center_id = require_center_id(actor)
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=None,
        )

        student = self._student_repository.get_by_id_in_center(
            student_id=student_id,
            center_id=center_id,
        )
        if student is None:
            raise ValidationError({"student_id": "O'quvchi ushbu markazda topilmadi."})

        group = self._group_repository.get_by_id_in_center(
            group_id=group_id,
            center_id=center_id,
        )
        if group is None:
            raise ValidationError({"group_id": "Guruh ushbu markazda topilmadi."})

        if effective_branch_id is not None and group.branch_id != effective_branch_id:
            raise ValidationError(
                {"group_id": "Bu guruh sizning filialingizga tegishli emas."}
            )

        if self._enrollment_repository.exists_by_student_and_group(
            student_id=student_id,
            group_id=group_id,
            center_id=center_id,
        ):
            raise ValidationError("O'quvchi bu guruhga allaqachon yozilgan.")

        self._validate_discount(discount=discount, course_price=group.course.price)
        self._validate_dates(start_date=start_date, end_date=end_date)

        enrollment = self._enrollment_repository.create_enrollment(
            center_id=center_id,
            student_id=student_id,
            group_id=group_id,
            status=status,
            discount=discount,
            discount_note=discount_note,
            start_date=start_date,
            end_date=end_date,
        )

        if group.teacher_id is not None and group.teacher_id != actor.id:
            notify_user(
                center_id=center_id,
                user_id=group.teacher_id,
                title="Guruhga yangi o'quvchi qo'shildi",
                message=f"{student.full_name} → {group.title}",
                notification_type=NotificationType.ENROLLMENT,
                link=f"/groups/{group.id}",
            )

        if student.user_id is not None:
            notify_user(
                center_id=center_id,
                user_id=student.user_id,
                title="Siz guruhga qo'shildingiz",
                message=group.title,
                notification_type=NotificationType.ENROLLMENT,
                link="/my-profile",
            )

        return enrollment

    def update_enrollment(
        self,
        *,
        actor: CustomUser,
        enrollment_id: UUID,
        status: EnrollmentStatus | None = None,
        discount: Decimal | None = None,
        discount_note: str | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        clear_end_date: bool = False,
    ) -> Enrollment:
        enrollment = self.get_enrollment(actor=actor, enrollment_id=enrollment_id)

        if discount is not None:
            self._validate_discount(
                discount=discount,
                course_price=enrollment.group.course.price,
            )

        effective_start = (
            start_date if start_date is not None else enrollment.start_date
        )
        effective_end = (
            None
            if clear_end_date
            else (end_date if end_date is not None else enrollment.end_date)
        )
        self._validate_dates(start_date=effective_start, end_date=effective_end)

        return self._enrollment_repository.update_enrollment(
            enrollment=enrollment,
            status=status,
            discount=discount,
            discount_note=discount_note,
            start_date=start_date,
            end_date=end_date,
            clear_end_date=clear_end_date,
        )
