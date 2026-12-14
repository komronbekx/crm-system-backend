from uuid import UUID

from django.db.models import QuerySet
from rest_framework.exceptions import NotFound

from apps.academics.models import Student
from apps.academics.repositories import StudentRepository
from apps.academics.services.common import require_center_id
from apps.users.models import CustomUser


class StudentService:
    def __init__(self, repository: StudentRepository) -> None:
        self._repository = repository

    def list_students(
        self,
        *,
        actor: CustomUser,
        search: str | None = None,
    ) -> QuerySet[Student]:
        center_id = require_center_id(actor)
        return self._repository.list_by_center(center_id=center_id, search=search)

    def get_student(self, *, actor: CustomUser, student_id: UUID) -> Student:
        center_id = require_center_id(actor)
        student = self._repository.get_by_id_in_center(
            student_id=student_id,
            center_id=center_id,
        )
        if student is None:
            raise NotFound("O'quvchi topilmadi.")
        return student

    def create_student(
        self,
        *,
        actor: CustomUser,
        full_name: str,
        phone_number: str,
    ) -> Student:
        center_id = require_center_id(actor)
        return self._repository.create_student(
            center_id=center_id,
            full_name=full_name,
            phone_number=phone_number,
        )

    def update_student(
        self,
        *,
        actor: CustomUser,
        student_id: UUID,
        full_name: str | None = None,
        phone_number: str | None = None,
    ) -> Student:
        student = self.get_student(actor=actor, student_id=student_id)
        return self._repository.update_student(
            student=student,
            full_name=full_name,
            phone_number=phone_number,
        )
