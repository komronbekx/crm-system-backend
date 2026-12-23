from decimal import Decimal
from uuid import UUID

from django.db.models import QuerySet

from apps.academics.models import Course
from apps.core.repositories import BaseRepository


class CourseRepository(BaseRepository):
    model = Course

    def list_by_center(
        self,
        *,
        center_id: UUID,
        branch_id: UUID | None = None,
    ) -> QuerySet[Course]:
        qs = (
            Course.objects.filter(center_id=center_id)
            .select_related("branch")
            .order_by("-created_at")
        )
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        return qs

    def get_by_id_in_center(
        self,
        *,
        course_id: UUID,
        center_id: UUID,
        branch_id: UUID | None = None,
    ) -> Course | None:
        qs = Course.objects.filter(id=course_id, center_id=center_id).select_related(
            "branch"
        )
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
        return qs.first()

    def create_course(
        self,
        *,
        center_id: UUID,
        title: str,
        description: str,
        price: Decimal,
        branch_id: UUID | None = None,
    ) -> Course:
        course = Course.objects.create(
            center_id=center_id,
            title=title,
            description=description,
            price=price,
            branch_id=branch_id,
        )
        return Course.objects.select_related("branch").get(id=course.id)

    def update_course(
        self,
        *,
        course: Course,
        title: str | None = None,
        description: str | None = None,
        price: Decimal | None = None,
        branch_id: UUID | None = None,
    ) -> Course:
        if title is not None:
            course.title = title
        if description is not None:
            course.description = description
        if price is not None:
            course.price = price
        if branch_id is not None:
            course.branch_id = branch_id
        course.save()
        return Course.objects.select_related("branch").get(id=course.id)
