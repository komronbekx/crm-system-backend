from decimal import Decimal
from uuid import UUID

from django.db.models import QuerySet
from rest_framework.exceptions import NotFound, ValidationError

from apps.academics.models import Course
from apps.academics.repositories import CourseRepository
from apps.academics.services.common import require_center_id
from apps.branches.helpers import resolve_effective_branch_id
from apps.users.models import CustomUser


class CourseService:
    def __init__(self, repository: CourseRepository) -> None:
        self._repository = repository

    def list_courses(
        self,
        *,
        actor: CustomUser,
        branch_id: UUID | None = None,
    ) -> QuerySet[Course]:
        center_id = require_center_id(actor)
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=branch_id,
        )
        return self._repository.list_by_center(
            center_id=center_id,
            branch_id=effective_branch_id,
        )

    def get_course(self, *, actor: CustomUser, course_id: UUID) -> Course:
        center_id = require_center_id(actor)
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=None,
        )
        course = self._repository.get_by_id_in_center(
            course_id=course_id,
            center_id=center_id,
            branch_id=effective_branch_id,
        )
        if course is None:
            raise NotFound("Kurs topilmadi.")
        return course

    def create_course(
        self,
        *,
        actor: CustomUser,
        title: str,
        description: str,
        price: Decimal,
        branch_id: UUID | None = None,
    ) -> Course:
        center_id = require_center_id(actor)
        if price < Decimal("0.00"):
            raise ValidationError({"price": "Kurs narxi manfiy bo'lishi mumkin emas."})
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=branch_id,
        )
        return self._repository.create_course(
            center_id=center_id,
            title=title,
            description=description,
            price=price,
            branch_id=effective_branch_id,
        )

    def update_course(
        self,
        *,
        actor: CustomUser,
        course_id: UUID,
        title: str | None = None,
        description: str | None = None,
        price: Decimal | None = None,
        branch_id: UUID | None = None,
    ) -> Course:
        course = self.get_course(actor=actor, course_id=course_id)
        if price is not None and price < Decimal("0.00"):
            raise ValidationError({"price": "Kurs narxi manfiy bo'lishi mumkin emas."})
        effective_branch_id = (
            resolve_effective_branch_id(
                actor=actor,
                requested_branch_id=branch_id,
            )
            if branch_id is not None
            else None
        )
        return self._repository.update_course(
            course=course,
            title=title,
            description=description,
            price=price,
            branch_id=effective_branch_id,
        )
