from uuid import UUID

from django.db.models import QuerySet
from rest_framework.exceptions import NotFound, ValidationError

from apps.academics.models import Group
from apps.academics.repositories import CourseRepository, GroupRepository
from apps.academics.services.common import require_center_id
from apps.branches.helpers import resolve_effective_branch_id
from apps.branches.repositories import BranchRepository
from apps.users.models import CustomUser, UserRole
from apps.users.repositories import UserRepository


class GroupService:
    def __init__(
        self,
        group_repository: GroupRepository,
        course_repository: CourseRepository,
        user_repository: UserRepository,
        branch_repository: BranchRepository | None = None,
    ) -> None:
        self._group_repository = group_repository
        self._course_repository = course_repository
        self._user_repository = user_repository
        self._branch_repository = branch_repository or BranchRepository()

    def _validate_course(self, *, course_id: UUID, center_id: UUID) -> None:
        course = self._course_repository.get_by_id_in_center(
            course_id=course_id,
            center_id=center_id,
        )
        if course is None:
            raise ValidationError({"course_id": "Kurs ushbu markazda topilmadi."})

    def _validate_teacher(self, *, teacher_id: UUID, center_id: UUID) -> None:
        teacher = self._user_repository.get_by_id_in_center(
            user_id=teacher_id,
            center_id=center_id,
        )
        if teacher is None:
            raise ValidationError(
                {"teacher_id": "O'qituvchi ushbu markazda topilmadi."}
            )
        if teacher.role != UserRole.TEACHER:
            raise ValidationError(
                {"teacher_id": "Tanlangan foydalanuvchi TEACHER rolida bo'lishi shart."}
            )

    def _validate_branch(self, *, branch_id: UUID, center_id: UUID) -> None:
        branch = self._branch_repository.get_by_id_in_center(
            branch_id=branch_id,
            center_id=center_id,
        )
        if branch is None:
            raise ValidationError({"branch_id": "Filial ushbu markazda topilmadi."})

    def list_groups(
        self,
        *,
        actor: CustomUser,
        branch_id: UUID | None = None,
    ) -> QuerySet[Group]:
        center_id = require_center_id(actor)
        teacher_id = actor.id if actor.role == UserRole.TEACHER else None
        effective_branch_id = resolve_effective_branch_id(
            actor=actor,
            requested_branch_id=branch_id,
        )
        return self._group_repository.list_by_center(
            center_id=center_id,
            teacher_id=teacher_id,
            branch_id=effective_branch_id,
        )

    def get_group(self, *, actor: CustomUser, group_id: UUID) -> Group:
        center_id = require_center_id(actor)
        teacher_id = actor.id if actor.role == UserRole.TEACHER else None
        group = self._group_repository.get_by_id_in_center(
            group_id=group_id,
            center_id=center_id,
            teacher_id=teacher_id,
        )
        if group is None:
            raise NotFound("Guruh topilmadi.")
        return group

    def create_group(
        self,
        *,
        actor: CustomUser,
        title: str,
        course_id: UUID,
        teacher_id: UUID,
        branch_id: UUID | None = None,
    ) -> Group:
        center_id = require_center_id(actor)
        self._validate_course(course_id=course_id, center_id=center_id)
        self._validate_teacher(teacher_id=teacher_id, center_id=center_id)
        if branch_id is not None:
            self._validate_branch(branch_id=branch_id, center_id=center_id)
        return self._group_repository.create_group(
            center_id=center_id,
            title=title,
            course_id=course_id,
            teacher_id=teacher_id,
            branch_id=branch_id,
        )

    def update_group(
        self,
        *,
        actor: CustomUser,
        group_id: UUID,
        title: str | None = None,
        course_id: UUID | None = None,
        teacher_id: UUID | None = None,
        branch_id: UUID | None = None,
    ) -> Group:
        group = self.get_group(actor=actor, group_id=group_id)
        center_id = require_center_id(actor)
        if course_id is not None:
            self._validate_course(course_id=course_id, center_id=center_id)
        if teacher_id is not None:
            self._validate_teacher(teacher_id=teacher_id, center_id=center_id)
        if branch_id is not None:
            self._validate_branch(branch_id=branch_id, center_id=center_id)
        return self._group_repository.update_group(
            group=group,
            title=title,
            course_id=course_id,
            teacher_id=teacher_id,
            branch_id=branch_id,
        )
