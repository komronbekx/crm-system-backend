from uuid import UUID

from django.db.models import QuerySet

from apps.academics.models import Group
from apps.core.repositories import BaseRepository


class GroupRepository(BaseRepository):
    model = Group

    def list_by_center(
        self,
        *,
        center_id: UUID,
        teacher_id: UUID | None = None,
        branch_id: UUID | None = None,
    ) -> QuerySet[Group]:
        qs = (
            Group.objects.filter(center_id=center_id)
            .select_related("course", "teacher", "branch")
            .order_by("-created_at")
        )
        if teacher_id is not None:
            qs = qs.filter(teacher_id=teacher_id)
        if branch_id is not None:
            qs = qs.filter(branch_id=branch_id)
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
            "branch",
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
        branch_id: UUID | None = None,
    ) -> Group:
        group = Group.objects.create(
            center_id=center_id,
            title=title,
            course_id=course_id,
            teacher_id=teacher_id,
            branch_id=branch_id,
        )
        return Group.objects.select_related("course", "teacher", "branch").get(
            id=group.id,
        )

    def update_group(
        self,
        *,
        group: Group,
        title: str | None = None,
        course_id: UUID | None = None,
        teacher_id: UUID | None = None,
        branch_id: UUID | None = None,
    ) -> Group:
        if title is not None:
            group.title = title
        if course_id is not None:
            group.course_id = course_id
        if teacher_id is not None:
            group.teacher_id = teacher_id
        if branch_id is not None:
            group.branch_id = branch_id
        group.save()
        return Group.objects.select_related("course", "teacher", "branch").get(
            id=group.id,
        )
