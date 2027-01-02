from datetime import date, time
from decimal import Decimal

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.academics.models import Course, Enrollment, EnrollmentStatus, Group, Student
from apps.attendance.models import AttendanceStatus, Lesson
from apps.users.models import Center, CustomUser, UserRole


class AttendanceTests(APITestCase):
    def setUp(self) -> None:
        self.center_a = Center.objects.create(name="Markaz A")
        self.center_b = Center.objects.create(name="Markaz B")

        self.teacher_a1 = CustomUser.objects.create_user(
            phone_number="+998901111111",
            password="StrongPassword123!",
            full_name="Teacher A1",
            role=UserRole.TEACHER,
            center=self.center_a,
        )
        self.teacher_a2 = CustomUser.objects.create_user(
            phone_number="+998902222222",
            password="StrongPassword123!",
            full_name="Teacher A2",
            role=UserRole.TEACHER,
            center=self.center_a,
        )
        self.accountant_a = CustomUser.objects.create_user(
            phone_number="+998903333333",
            password="StrongPassword123!",
            full_name="Accountant A",
            role=UserRole.ACCOUNTANT,
            center=self.center_a,
        )
        self.teacher_b = CustomUser.objects.create_user(
            phone_number="+998904444444",
            password="StrongPassword123!",
            full_name="Teacher B",
            role=UserRole.TEACHER,
            center=self.center_b,
        )

        self.course_a = Course.objects.create(
            title="Python",
            description="",
            price=Decimal("800000.00"),
            center=self.center_a,
        )
        self.group_a1 = Group.objects.create(
            title="Python-01",
            course=self.course_a,
            teacher=self.teacher_a1,
            center=self.center_a,
        )
        self.group_a2 = Group.objects.create(
            title="Python-02",
            course=self.course_a,
            teacher=self.teacher_a2,
            center=self.center_a,
        )

        self.student_enrolled = Student.objects.create(
            full_name="Ali",
            phone_number="+998905555555",
            center=self.center_a,
        )
        self.student_not_in_group = Student.objects.create(
            full_name="Vali",
            phone_number="+998906666666",
            center=self.center_a,
        )
        Enrollment.objects.create(
            student=self.student_enrolled,
            group=self.group_a1,
            status=EnrollmentStatus.ACTIVE,
            start_date=date(2026, 12, 1),
            center=self.center_a,
        )

        self.lesson_a1 = Lesson.objects.create(
            group=self.group_a1,
            lesson_date=timezone.localdate(),
            start_time=time(14, 0),
            end_time=time(16, 0),
            center=self.center_a,
        )

    def test_teacher_marks_and_updates_attendance_for_own_group(self) -> None:
        self.client.force_authenticate(user=self.teacher_a1)
        url = reverse("lessons-attendance", kwargs={"lesson_id": self.lesson_a1.id})

        res1 = self.client.post(
            url,
            {
                "items": [
                    {
                        "student_id": str(self.student_enrolled.id),
                        "status": AttendanceStatus.PRESENT,
                    }
                ]
            },
            format="json",
        )
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        self.assertEqual(res1.data[0]["status"], AttendanceStatus.PRESENT)

        res2 = self.client.post(
            url,
            {
                "items": [
                    {
                        "student_id": str(self.student_enrolled.id),
                        "status": AttendanceStatus.ABSENT_EXCUSED,
                    }
                ]
            },
            format="json",
        )
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res2.data), 1)
        self.assertEqual(res2.data[0]["status"], AttendanceStatus.ABSENT_EXCUSED)

    def test_other_teacher_cannot_create_lesson_or_mark_attendance(self) -> None:
        self.client.force_authenticate(user=self.teacher_a2)
        res_lesson = self.client.post(
            reverse("lessons-list-create"),
            {
                "group_id": str(self.group_a1.id),
                "lesson_date": "2026-12-15",
                "start_time": "14:00:00",
                "end_time": "16:00:00",
            },
        )
        res_att = self.client.get(
            reverse("lessons-attendance", kwargs={"lesson_id": self.lesson_a1.id})
        )
        self.assertEqual(res_lesson.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(res_att.status_code, status.HTTP_404_NOT_FOUND)

    def test_cannot_mark_attendance_for_non_enrolled_student(self) -> None:
        self.client.force_authenticate(user=self.teacher_a1)
        res = self.client.post(
            reverse("lessons-attendance", kwargs={"lesson_id": self.lesson_a1.id}),
            {
                "items": [
                    {
                        "student_id": str(self.student_not_in_group.id),
                        "status": AttendanceStatus.PRESENT,
                    }
                ]
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_lesson_end_time_validation_and_accountant_readonly(self) -> None:
        self.client.force_authenticate(user=self.teacher_a1)
        bad_time = self.client.post(
            reverse("lessons-list-create"),
            {
                "group_id": str(self.group_a1.id),
                "lesson_date": "2026-12-15",
                "start_time": "16:00:00",
                "end_time": "14:00:00",
            },
        )
        self.assertEqual(bad_time.status_code, status.HTTP_400_BAD_REQUEST)

        self.client.force_authenticate(user=self.accountant_a)
        self.assertEqual(
            self.client.get(reverse("lessons-list-create")).status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.post(reverse("lessons-list-create"), {}).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_cross_tenant_lesson_isolation(self) -> None:
        self.client.force_authenticate(user=self.teacher_b)
        res = self.client.get(
            reverse("lessons-attendance", kwargs={"lesson_id": self.lesson_a1.id})
        )
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
