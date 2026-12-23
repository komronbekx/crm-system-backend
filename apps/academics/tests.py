from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.academics.models import Course, Group
from apps.users.models import Center, CustomUser, UserRole


class CourseAndGroupTests(APITestCase):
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
        self.admin_a = CustomUser.objects.create_user(
            phone_number="+998902222222",
            password="StrongPassword123!",
            full_name="Admin A",
            role=UserRole.ADMIN,
            center=self.center_a,
        )
        self.teacher_a1 = CustomUser.objects.create_user(
            phone_number="+998903333333",
            password="StrongPassword123!",
            full_name="Teacher A1",
            role=UserRole.TEACHER,
            center=self.center_a,
        )
        self.teacher_a2 = CustomUser.objects.create_user(
            phone_number="+998904444444",
            password="StrongPassword123!",
            full_name="Teacher A2",
            role=UserRole.TEACHER,
            center=self.center_a,
        )
        self.teacher_b = CustomUser.objects.create_user(
            phone_number="+998905555555",
            password="StrongPassword123!",
            full_name="Teacher B",
            role=UserRole.TEACHER,
            center=self.center_b,
        )

        self.course_a = Course.objects.create(
            title="Python Backend",
            description="Django + DRF",
            price=Decimal("800000.00"),
            center=self.center_a,
        )
        self.course_b = Course.objects.create(
            title="Frontend React",
            description="React",
            price=Decimal("700000.00"),
            center=self.center_b,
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
        self.group_b = Group.objects.create(
            title="React-01",
            course=self.course_b,
            teacher=self.teacher_b,
            center=self.center_b,
        )

    def test_cross_tenant_isolation_for_courses_and_groups(self) -> None:
        self.client.force_authenticate(user=self.director_a)

        res_course = self.client.get(
            reverse("courses-detail", kwargs={"course_id": self.course_b.id})
        )
        res_group = self.client.get(
            reverse("groups-detail", kwargs={"group_id": self.group_b.id})
        )
        self.assertEqual(res_course.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(res_group.status_code, status.HTTP_404_NOT_FOUND)

    def test_cannot_create_group_with_other_center_course_or_teacher(self) -> None:
        self.client.force_authenticate(user=self.admin_a)

        res_bad_course = self.client.post(
            reverse("groups-list-create"),
            {
                "title": "Xato guruh",
                "course_id": str(self.course_b.id),
                "teacher_id": str(self.teacher_a1.id),
            },
        )
        res_bad_teacher = self.client.post(
            reverse("groups-list-create"),
            {
                "title": "Xato guruh 2",
                "course_id": str(self.course_a.id),
                "teacher_id": str(self.teacher_b.id),
            },
        )
        self.assertEqual(res_bad_course.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res_bad_teacher.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_assign_non_teacher_as_group_teacher(self) -> None:
        self.client.force_authenticate(user=self.director_a)
        res = self.client.post(
            reverse("groups-list-create"),
            {
                "title": "Admin teacher emas",
                "course_id": str(self.course_a.id),
                "teacher_id": str(self.admin_a.id),
            },
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_teacher_sees_only_own_groups_and_cannot_create(self) -> None:
        self.client.force_authenticate(user=self.teacher_a1)

        res_list = self.client.get(reverse("groups-list-create"))
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)
        ids = {item["id"] for item in res_list.data["results"]}
        self.assertIn(str(self.group_a1.id), ids)
        self.assertNotIn(str(self.group_a2.id), ids)

        res_other = self.client.get(
            reverse("groups-detail", kwargs={"group_id": self.group_a2.id})
        )
        res_create = self.client.post(reverse("groups-list-create"), {})
        self.assertEqual(res_other.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(res_create.status_code, status.HTTP_403_FORBIDDEN)

    def test_course_price_cannot_be_negative(self) -> None:
        self.client.force_authenticate(user=self.director_a)
        res = self.client.post(
            reverse("courses-list-create"),
            {
                "title": "Manfiy kurs",
                "description": "",
                "price": "-100.00",
            },
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
