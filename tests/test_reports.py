from datetime import date, time
from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.academics.models import Course, Enrollment, EnrollmentStatus, Group, Student
from apps.attendance.models import Attendance, AttendanceStatus, Lesson
from apps.finance.models import Charge, Payment, PaymentStatus, PaymentType
from apps.users.models import Center, CustomUser, UserRole


class ReportTests(APITestCase):
    def setUp(self) -> None:
        self.center_a = Center.objects.create(name="Markaz A")
        self.center_b = Center.objects.create(name="Markaz B")

        self.director_a = CustomUser.objects.create_user(
            phone_number="+998901111111",
            password="StrongPassword123!",
            full_name="Direktor A",
            role=UserRole.DIRECTOR,
            center=self.center_a,
        )
        self.teacher_a = CustomUser.objects.create_user(
            phone_number="+998902222222",
            password="StrongPassword123!",
            full_name="Teacher A",
            role=UserRole.TEACHER,
            center=self.center_a,
        )
        self.director_b = CustomUser.objects.create_user(
            phone_number="+998903333333",
            password="StrongPassword123!",
            full_name="Direktor B",
            role=UserRole.DIRECTOR,
            center=self.center_b,
        )

        self.course_a = Course.objects.create(
            title="Python",
            description="",
            price=Decimal("800000.00"),
            center=self.center_a,
        )
        self.group_a = Group.objects.create(
            title="Python-01",
            course=self.course_a,
            teacher=self.teacher_a,
            center=self.center_a,
        )
        self.student_a = Student.objects.create(
            full_name="Ali",
            phone_number="+998904444444",
            center=self.center_a,
        )
        self.enrollment_a = Enrollment.objects.create(
            student=self.student_a,
            group=self.group_a,
            status=EnrollmentStatus.ACTIVE,
            start_date=date(2026, 12, 1),
            center=self.center_a,
        )

        Charge.objects.create(
            enrollment=self.enrollment_a,
            for_month=date(2026, 12, 1),
            amount=Decimal("800000.00"),
            center=self.center_a,
        )
        Payment.objects.create(
            enrollment=self.enrollment_a,
            payment_type=PaymentType.CASH,
            amount=Decimal("500000.00"),
            payment_date=date(2026, 12, 5),
            status=PaymentStatus.ACTIVE,
            center=self.center_a,
        )
        Payment.objects.create(
            enrollment=self.enrollment_a,
            payment_type=PaymentType.CARD,
            amount=Decimal("300000.00"),
            payment_date=date(2026, 12, 6),
            status=PaymentStatus.CANCELLED,
            center=self.center_a,
        )

        lesson_a = Lesson.objects.create(
            group=self.group_a,
            lesson_date=date(2026, 12, 10),
            start_time=time(14, 0),
            end_time=time(16, 0),
            center=self.center_a,
        )
        Attendance.objects.create(
            student=self.student_a,
            lesson=lesson_a,
            status=AttendanceStatus.PRESENT,
            center=self.center_a,
        )

    def test_dashboard_metrics_and_date_filter(self) -> None:
        self.client.force_authenticate(user=self.director_a)
        res = self.client.get(reverse("reports-dashboard"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["total_students"], 1)
        self.assertEqual(res.data["active_enrollments"], 1)
        self.assertEqual(res.data["total_groups"], 1)
        self.assertEqual(Decimal(res.data["total_revenue"]), Decimal("500000.00"))
        self.assertEqual(Decimal(res.data["cash_revenue"]), Decimal("500000.00"))
        self.assertEqual(Decimal(res.data["card_revenue"]), Decimal("0.00"))
        self.assertEqual(Decimal(res.data["total_debt"]), Decimal("300000.00"))
        self.assertEqual(res.data["debtors_count"], 1)

        bad_range = self.client.get(
            reverse("reports-dashboard"),
            {"start_date": "2026-12-10", "end_date": "2026-12-01"},
        )
        self.assertEqual(bad_range.status_code, status.HTTP_400_BAD_REQUEST)

    def test_groups_report_and_cross_tenant_isolation(self) -> None:
        self.client.force_authenticate(user=self.director_a)
        res_a = self.client.get(reverse("reports-groups"))
        self.assertEqual(res_a.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_a.data), 1)
        self.assertEqual(res_a.data[0]["active_students_count"], 1)
        self.assertEqual(res_a.data[0]["lessons_count"], 1)
        self.assertEqual(Decimal(res_a.data[0]["attendance_rate"]), Decimal("100.00"))

        self.client.force_authenticate(user=self.director_b)
        res_b = self.client.get(reverse("reports-dashboard"))
        self.assertEqual(res_b.data["total_students"], 0)
        self.assertEqual(Decimal(res_b.data["total_revenue"]), Decimal("0.00"))

    def test_teacher_forbidden_on_reports(self) -> None:
        self.client.force_authenticate(user=self.teacher_a)
        self.assertEqual(
            self.client.get(reverse("reports-dashboard")).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get(reverse("reports-groups")).status_code,
            status.HTTP_403_FORBIDDEN,
        )
