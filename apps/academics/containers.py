from apps.academics.repositories import (
    CourseRepository,
    EnrollmentRepository,
    GroupRepository,
    StudentRepository,
)
from apps.academics.services import (
    CourseService,
    EnrollmentService,
    GroupService,
    StudentService,
)
from apps.users.repositories import UserRepository


def get_course_service() -> CourseService:
    return CourseService(repository=CourseRepository())


def get_group_service() -> GroupService:
    return GroupService(
        group_repository=GroupRepository(),
        course_repository=CourseRepository(),
        user_repository=UserRepository(),
    )


def get_student_service() -> StudentService:
    return StudentService(repository=StudentRepository())


def get_enrollment_service() -> EnrollmentService:
    return EnrollmentService(
        enrollment_repository=EnrollmentRepository(),
        student_repository=StudentRepository(),
        group_repository=GroupRepository(),
    )
