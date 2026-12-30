from apps.academics.repositories import EnrollmentRepository, GroupRepository
from apps.attendance.repositories import (
    AttendancePointsRepository,
    AttendanceRepository,
    LessonRepository,
)
from apps.attendance.services import (
    AttendanceNotifierService,
    AttendanceService,
    BulkLessonService,
    LessonService,
)


def get_lesson_service() -> LessonService:
    return LessonService(
        lesson_repository=LessonRepository(),
        group_repository=GroupRepository(),
    )


def get_bulk_lesson_service() -> BulkLessonService:
    return BulkLessonService(
        lesson_repository=LessonRepository(),
        group_repository=GroupRepository(),
    )


def get_attendance_service() -> AttendanceService:
    attendance_repo = AttendanceRepository()
    return AttendanceService(
        attendance_repository=attendance_repo,
        lesson_repository=LessonRepository(),
        enrollment_repository=EnrollmentRepository(),
        points_repository=AttendancePointsRepository(),
        notifier_service=AttendanceNotifierService(
            attendance_repository=attendance_repo,
        ),
    )
