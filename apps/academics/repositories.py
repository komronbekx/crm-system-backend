from decimal import Decimal
from uuid import UUID

from django.db.models import QuerySet

from apps.academics.models import Course, Group
from apps.core.repositories import BaseRepository


class CourseRepository(BaseRepository):
    model = Course

    def list_by_center(self, *, center_id: UUID) -> QuerySet[Course]:
        return Course.objects.filter(center_id=center_id).order_by("-created_at")

    def get_by_id_in_center(self, *, course_id: UUID, center_id: UUID) -> Course | None:
        return Course.objects.filter(id=course_id, center_id=center_id).first()

    def create_course(
        self,
        *,
        center_id: UUID,
        title: str,
        description: str,
        price: Decimal,
    ) -> Course:
        return Course.objects.create(
            center_id=center_id,
            title=title,
            description=description,
            price=price,
        )

    def update_course(
        self,
        *,
        course: Course,
        title: str | None = None,
        description: str | None = None,
        price: Decimal | None = None,
    ) -> Course:
        if title is not None:
            course.title = title
        if description is not None:
            course.description = description
        if price is not None:
            course.price = price
        course.save()
        return course


class GroupRepository(BaseRepository):
    model = Group

    def list_by_center(
        self,
        *,
        center_id: UUID,
        teacher_id: UUID | None = None,
    ) -> QuerySet[Group]:
        qs = (
            Group.objects.filter(center_id=center_id)
            .select_related("course", "teacher")
            .order_by("-created_at")
        )
        if teacher_id is not None:
            qs = qs.filter(teacher_id=teacher_id)
        return qs

    def get_by_id_in_center(
        self,
        *,
        group_id: UUID,
        center_id: UUID,
        teacher_id: UUID | None = None,
    ) -> Group | None:
        qs = Group.objects.filter(id=group_id, center_id=center_id).select_related(
            "course",
            "teacher",
        )
        if teacher_id is not None:
            qs = qs.filter(teacher_id=teacher_id)
        return qs.first()

    def create_group(
        self,
        *,
        center_id: UUID,
        title: str,
        course_id: UUID,
        teacher_id: UUID,
    ) -> Group:
        group = Group.objects.create(
            center_id=center_id,
            title=title,
            course_id=course_id,
            teacher_id=teacher_id,
        )
        return (
            Group.objects.select_related("course", "teacher")
            .get(id=group.id)
        )

    def update_group(
        self,
        *,
        group: Group,
        title: str | None = None,
        course_id: UUID | None = None,
        teacher_id: UUID | None = None,
    ) -> Group:
        if title is not None:
            group.title = title
        if course_id is not None:
            group.course_id = course_id
        if teacher_id is not None:
            group.teacher_id = teacher_id
        group.save()
        return (
            Group.objects.select_related("course", "teacher")
            .get(id=group.id)
        )
