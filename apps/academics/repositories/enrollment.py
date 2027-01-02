from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db.models import QuerySet

from apps.academics.models import Enrollment, EnrollmentStatus
from apps.core.repositories import BaseRepository


class EnrollmentRepository(BaseRepository):
    model = Enrollment

    def list_by_center(
        self,
        *,
        center_id: UUID,
        teacher_id: UUID | None = None,
        group_id: UUID | None = None,
        student_id: UUID | None = None,
        status: EnrollmentStatus | None = None,
        branch_id: UUID | None = None,
    ) -> QuerySet[Enrollment]:
        qs = (
            Enrollment.objects.filter(center_id=center_id)
            .select_related("student", "group", "group__course", "group__branch")
            .order_by("-created_at")
        )
        if teacher_id is not None:
            qs = qs.filter(group__teacher_id=teacher_id)
        if group_id is not None:
            qs = qs.filter(group_id=group_id)
        if student_id is not None:
            qs = qs.filter(student_id=student_id)
        if status is not None:
            qs = qs.filter(status=status)
        if branch_id is not None:
            qs = qs.filter(group__branch_id=branch_id)
        return qs

    def get_by_id_in_center(
        self,
        *,
        enrollment_id: UUID,
        center_id: UUID,
        teacher_id: UUID | None = None,
        branch_id: UUID | None = None,
    ) -> Enrollment | None:
        qs = Enrollment.objects.filter(
            id=enrollment_id,
            center_id=center_id,
        ).select_related("student", "group", "group__course", "group__branch")
        if teacher_id is not None:
            qs = qs.filter(group__teacher_id=teacher_id)
        if branch_id is not None:
            qs = qs.filter(group__branch_id=branch_id)
        return qs.first()

    def exists_by_student_and_group(
        self,
        *,
        student_id: UUID,
        group_id: UUID,
        center_id: UUID,
    ) -> bool:
        return Enrollment.objects.filter(
            student_id=student_id,
            group_id=group_id,
            center_id=center_id,
        ).exists()

    def create_enrollment(
        self,
        *,
        center_id: UUID,
        student_id: UUID,
        group_id: UUID,
        status: EnrollmentStatus,
        discount: Decimal,
        discount_note: str,
        start_date: date,
        end_date: date | None,
    ) -> Enrollment:
        enrollment = Enrollment.objects.create(
            center_id=center_id,
            student_id=student_id,
            group_id=group_id,
            status=status,
            discount=discount,
            discount_note=discount_note,
            start_date=start_date,
            end_date=end_date,
        )
        return Enrollment.objects.select_related(
            "student",
            "group",
            "group__course",
            "group__branch",
        ).get(id=enrollment.id)

    def update_enrollment(
        self,
        *,
        enrollment: Enrollment,
        status: EnrollmentStatus | None = None,
        discount: Decimal | None = None,
        discount_note: str | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        clear_end_date: bool = False,
    ) -> Enrollment:
        if status is not None:
            enrollment.status = status
        if discount is not None:
            enrollment.discount = discount
        if discount_note is not None:
            enrollment.discount_note = discount_note
        if start_date is not None:
            enrollment.start_date = start_date
        if clear_end_date:
            enrollment.end_date = None
        elif end_date is not None:
            enrollment.end_date = end_date
        enrollment.save()
        return Enrollment.objects.select_related(
            "student",
            "group",
            "group__course",
            "group__branch",
        ).get(id=enrollment.id)

    def get_active_student_ids_in_group(
        self,
        *,
        group_id: UUID,
        center_id: UUID,
    ) -> set[UUID]:
        return set(
            Enrollment.objects.filter(
                group_id=group_id,
                center_id=center_id,
                status=EnrollmentStatus.ACTIVE,
            ).values_list("student_id", flat=True),
        )
