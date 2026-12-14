from apps.academics.repositories import CourseRepository, GroupRepository
from apps.academics.services import CourseService, GroupService
from apps.users.repositories import UserRepository


def get_course_service() -> CourseService:
    return CourseService(repository=CourseRepository())


def get_group_service() -> GroupService:
    return GroupService(
        group_repository=GroupRepository(),
        course_repository=CourseRepository(),
        user_repository=UserRepository(),
    )
