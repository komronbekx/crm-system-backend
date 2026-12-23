import uuid

from django.db import models

from apps.academics.models import Student
from apps.attendance.models.lesson import Lesson
from apps.users.models import Center


class AttendanceStatus(models.TextChoices):
    PRESENT = "present", "Keldi"
    ABSENT_EXCUSED = "absent_excused", "Sababli kelmadi"
    ABSENT_UNEXCUSED = "absent_unexcused", "Sababsiz kelmadi"


class Attendance(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="attendances",
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name="attendances",
    )
    status = models.CharField(
        max_length=25,
        choices=AttendanceStatus.choices,
    )
    center = models.ForeignKey(
        Center,
        on_delete=models.CASCADE,
        related_name="attendances",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "attendances"
        ordering = ["student__full_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "lesson"],
                name="unique_student_lesson_attendance",
            )
        ]

    def __str__(self) -> str:
        return f"{self.student.full_name} - {self.status}"
