from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.users.models import Center, CustomUser, UserRole


class UserAuthAndStaffTests(APITestCase):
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
        self.teacher_a = CustomUser.objects.create_user(
            phone_number="+998903333333",
            password="StrongPassword123!",
            full_name="Teacher A",
            role=UserRole.TEACHER,
            center=self.center_a,
        )
        self.teacher_b = CustomUser.objects.create_user(
            phone_number="+998904444444",
            password="StrongPassword123!",
            full_name="Teacher B",
            role=UserRole.TEACHER,
            center=self.center_b,
        )
        self.superuser = CustomUser.objects.create_superuser(
            phone_number="+998909999999",
            password="StrongPassword123!",
            full_name="Superuser",
        )

    def test_login_success_and_wrong_password(self) -> None:
        url = reverse("auth-login")
        ok = self.client.post(
            url,
            {"phone_number": "+998901111111", "password": "StrongPassword123!"},
        )
        self.assertEqual(ok.status_code, status.HTTP_200_OK)
        self.assertIn("access", ok.data)
        self.assertIn("refresh", ok.data)

        bad = self.client.post(
            url,
            {"phone_number": "+998901111111", "password": "WrongPassword!"},
        )
        self.assertEqual(bad.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_returns_profile_without_password(self) -> None:
        self.client.force_authenticate(user=self.director_a)
        res = self.client.get(reverse("users-me"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["phone_number"], "+998901111111")
        self.assertNotIn("password", res.data)

    def test_center_isolation_for_staff_list(self) -> None:
        self.client.force_authenticate(user=self.director_a)
        res = self.client.get(reverse("users-staff"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        returned_phones = {item["phone_number"] for item in res.data["results"]}
        self.assertIn(self.teacher_a.phone_number, returned_phones)
        self.assertNotIn(self.teacher_b.phone_number, returned_phones)
        for item in res.data["results"]:
            self.assertNotIn("password", item)

    def test_teacher_cannot_access_staff_endpoints(self) -> None:
        self.client.force_authenticate(user=self.teacher_a)
        res_get = self.client.get(reverse("users-staff"))
        res_post = self.client.post(reverse("users-staff"), {})
        self.assertEqual(res_get.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(res_post.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_cannot_create_director_or_admin(self) -> None:
        self.client.force_authenticate(user=self.admin_a)
        res_director = self.client.post(
            reverse("users-staff"),
            {
                "full_name": "Yangi Direktor",
                "phone_number": "+998905555555",
                "password": "StrongPassword123!",
                "role": UserRole.DIRECTOR,
            },
        )
        self.assertEqual(res_director.status_code, status.HTTP_400_BAD_REQUEST)

        res_admin = self.client.post(
            reverse("users-staff"),
            {
                "full_name": "Yangi Admin",
                "phone_number": "+998906666666",
                "password": "StrongPassword123!",
                "role": UserRole.ADMIN,
            },
        )
        self.assertEqual(res_admin.status_code, status.HTTP_403_FORBIDDEN)

    def test_director_can_create_staff_bound_to_own_center(self) -> None:
        self.client.force_authenticate(user=self.director_a)
        res = self.client.post(
            reverse("users-staff"),
            {
                "full_name": "Yangi Admin",
                "phone_number": "+998907777777",
                "password": "StrongPassword123!",
                "role": UserRole.ADMIN,
            },
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(str(res.data["center_id"]), str(self.center_a.id))
        self.assertNotIn("password", res.data)

    def test_user_without_center_is_blocked(self) -> None:
        self.client.force_authenticate(user=self.superuser)
        res = self.client.get(reverse("users-staff"))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
