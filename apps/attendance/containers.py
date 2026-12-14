from apps.academics.repositories import EnrollmentRepository, GroupRepository
from apps.attendance.repositories import AttendanceRepository, LessonRepository
from apps.attendance.services import AttendanceService, LessonService


def get_lesson_service() -> LessonService:
    return LessonService(
        lesson_repository=LessonRepository(),
        group_repository=GroupRepository(),
    )


def get_attendance_service() -> AttendanceService:
    return AttendanceService(
        attendance_repository=AttendanceRepository(),
        lesson_repository=LessonRepository(),
        enrollment_repository=EnrollmentRepository(),
    )
