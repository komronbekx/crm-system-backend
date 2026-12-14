from decimal import Decimal
from uuid import UUID

from django.db.models import QuerySet
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.academics.models import Course, Group
from apps.academics.repositories import CourseRepository, GroupRepository
from apps.users.models import CustomUser, UserRole
from apps.users.repositories import UserRepository


def _require_center_id(actor: CustomUser) -> UUID:
    if actor.center_id is None:
        raise PermissionDenied("Markazga biriktirilmagan foydalanuvchi bu amalni bajara olmaydi.")
    return actor.center_id


class CourseService:
    def __init__(self, repository: CourseRepository) -> None:
        self._repository = repository

    def list_courses(self, *, actor: CustomUser) -> QuerySet[Course]:
        center_id = _require_center_id(actor)
        return self._repository.list_by_center(center_id=center_id)

    def get_course(self, *, actor: CustomUser, course_id: UUID) -> Course:
        center_id = _require_center_id(actor)
        course = self._repository.get_by_id_in_center(
            course_id=course_id,
            center_id=center_id,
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
    ) -> Course:
        center_id = _require_center_id(actor)
        if price < Decimal("0.00"):
            raise ValidationError({"price": "Kurs narxi manfiy bo'lishi mumkin emas."})
        return self._repository.create_course(
            center_id=center_id,
            title=title,
            description=description,
            price=price,
        )

    def update_course(
        self,
        *,
        actor: CustomUser,
        course_id: UUID,
        title: str | None = None,
        description: str | None = None,
        price: Decimal | None = None,
    ) -> Course:
        course = self.get_course(actor=actor, course_id=course_id)
        if price is not None and price < Decimal("0.00"):
            raise ValidationError({"price": "Kurs narxi manfiy bo'lishi mumkin emas."})
        return self._repository.update_course(
            course=course,
            title=title,
            description=description,
            price=price,
        )


class GroupService:
    def __init__(
        self,
        group_repository: GroupRepository,
        course_repository: CourseRepository,
        user_repository: UserRepository,
    ) -> None:
        self._group_repository = group_repository
        self._course_repository = course_repository
        self._user_repository = user_repository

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
            raise ValidationError({"teacher_id": "O'qituvchi ushbu markazda topilmadi."})
        if teacher.role != UserRole.TEACHER:
            raise ValidationError(
                {"teacher_id": "Tanlangan foydalanuvchi TEACHER rolida bo'lishi shart."}
            )

    def list_groups(self, *, actor: CustomUser) -> QuerySet[Group]:
        center_id = _require_center_id(actor)
        teacher_id = actor.id if actor.role == UserRole.TEACHER else None
        return self._group_repository.list_by_center(
            center_id=center_id,
            teacher_id=teacher_id,
        )

    def get_group(self, *, actor: CustomUser, group_id: UUID) -> Group:
        center_id = _require_center_id(actor)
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
    ) -> Group:
        center_id = _require_center_id(actor)
        self._validate_course(course_id=course_id, center_id=center_id)
        self._validate_teacher(teacher_id=teacher_id, center_id=center_id)
        return self._group_repository.create_group(
            center_id=center_id,
            title=title,
            course_id=course_id,
            teacher_id=teacher_id,
        )

    def update_group(
        self,
        *,
        actor: CustomUser,
        group_id: UUID,
        title: str | None = None,
        course_id: UUID | None = None,
        teacher_id: UUID | None = None,
    ) -> Group:
        group = self.get_group(actor=actor, group_id=group_id)
        center_id = _require_center_id(actor)
        if course_id is not None:
            self._validate_course(course_id=course_id, center_id=center_id)
        if teacher_id is not None:
            self._validate_teacher(teacher_id=teacher_id, center_id=center_id)
        return self._group_repository.update_group(
            group=group,
            title=title,
            course_id=course_id,
            teacher_id=teacher_id,
        )
