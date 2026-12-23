from uuid import UUID

from django.db.models import Q, QuerySet

from apps.academics.models import Student
from apps.core.repositories import BaseRepository


class StudentRepository(BaseRepository):
    model = Student

    def list_by_center(
        self,
        *,
        center_id: UUID,
        search: str | None = None,
        branch_id: UUID | None = None,
    ) -> QuerySet[Student]:
        qs = (
            Student.objects.filter(center_id=center_id)
            .select_related("branch")
            .order_by("-created_at")
        )
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        if search:
            qs = qs.filter(
                Q(full_name__icontains=search) | Q(phone_number__icontains=search),
            )
        return qs

    def get_by_id_in_center(
        self,
        *,
        student_id: UUID,
        center_id: UUID,
        branch_id: UUID | None = None,
    ) -> Student | None:
        qs = Student.objects.filter(id=student_id, center_id=center_id).select_related(
            "branch",
        )
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        return qs.first()

    def create_student(
        self,
        *,
        center_id: UUID,
        full_name: str,
        phone_number: str,
        branch_id: UUID | None = None,
    ) -> Student:
        student = Student.objects.create(
            center_id=center_id,
            full_name=full_name,
            phone_number=phone_number,
            branch_id=branch_id,
        )
        return Student.objects.select_related("branch").get(id=student.id)

    def update_student(
        self,
        *,
        student: Student,
        full_name: str | None = None,
        phone_number: str | None = None,
        branch_id: UUID | None = None,
    ) -> Student:
        if full_name is not None:
            student.full_name = full_name
        if phone_number is not None:
            student.phone_number = phone_number
        if branch_id is not None:
            student.branch_id = branch_id
        student.save()
        return Student.objects.select_related("branch").get(id=student.id)
