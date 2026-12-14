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
    ) -> QuerySet[Student]:
        qs = Student.objects.filter(center_id=center_id).order_by("-created_at")
        if search:
            qs = qs.filter(
                Q(full_name__icontains=search) | Q(phone_number__icontains=search)
            )
        return qs

    def get_by_id_in_center(
        self,
        *,
        student_id: UUID,
        center_id: UUID,
    ) -> Student | None:
        return Student.objects.filter(id=student_id, center_id=center_id).first()

    def create_student(
        self,
        *,
        center_id: UUID,
        full_name: str,
        phone_number: str,
    ) -> Student:
        return Student.objects.create(
            center_id=center_id,
            full_name=full_name,
            phone_number=phone_number,
        )

    def update_student(
        self,
        *,
        student: Student,
        full_name: str | None = None,
        phone_number: str | None = None,
    ) -> Student:
        if full_name is not None:
            student.full_name = full_name
        if phone_number is not None:
            student.phone_number = phone_number
        student.save()
        return student
