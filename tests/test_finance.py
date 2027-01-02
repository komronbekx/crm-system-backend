from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.academics.models import Course, Enrollment, EnrollmentStatus, Group, Student
from apps.finance.models import Charge, Payment, PaymentStatus, PaymentType
from apps.users.models import Center, CustomUser, UserRole


class FinanceTests(APITestCase):
    def setUp(self) -> None:
        self.center_a = Center.objects.create(name="Markaz A")
        self.center_b = Center.objects.create(name="Markaz B")

        self.accountant_a = CustomUser.objects.create_user(
            phone_number="+998901111111",
            password="StrongPassword123!",
            full_name="Buxgalter A",
            role=UserRole.ACCOUNTANT,
            center=self.center_a,
        )
        self.teacher_a = CustomUser.objects.create_user(
            phone_number="+998902222222",
            password="StrongPassword123!",
            full_name="O'qituvchi A",
            role=UserRole.TEACHER,
            center=self.center_a,
        )
        self.accountant_b = CustomUser.objects.create_user(
            phone_number="+998903333333",
            password="StrongPassword123!",
            full_name="Buxgalter B",
            role=UserRole.ACCOUNTANT,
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
            full_name="Ali Valiyev",
            phone_number="+998904444444",
            center=self.center_a,
        )
        self.enrollment_a = Enrollment.objects.create(
            student=self.student_a,
            group=self.group_a,
            status=EnrollmentStatus.ACTIVE,
            discount=Decimal("100000.00"),
            discount_note="A'lochi",
            start_date=date(2026, 11, 1),
            center=self.center_a,
        )

    def test_auto_charge_uses_course_price_minus_discount_and_blocks_duplicate(
        self,
    ) -> None:
        self.client.force_authenticate(user=self.accountant_a)
        res = self.client.post(
            reverse("charges-list-create"),
            {
                "enrollment_id": str(self.enrollment_a.id),
                "for_month": "2026-12-14",
            },
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Decimal(res.data["amount"]), Decimal("700000.00"))
        self.assertEqual(res.data["for_month"], "2026-12-01")

        dup = self.client.post(
            reverse("charges-list-create"),
            {
                "enrollment_id": str(self.enrollment_a.id),
                "for_month": "2026-12-01",
            },
        )
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)

    def test_debt_calculation_with_multiple_charges_and_payment_cancellation(
        self,
    ) -> None:
        Charge.objects.create(
            enrollment=self.enrollment_a,
            for_month=date(2026, 11, 1),
            amount=Decimal("700000.00"),
            center=self.center_a,
        )
        Charge.objects.create(
            enrollment=self.enrollment_a,
            for_month=date(2026, 12, 1),
            amount=Decimal("700000.00"),
            center=self.center_a,
        )
        p1 = Payment.objects.create(
            enrollment=self.enrollment_a,
            payment_type=PaymentType.CASH,
            amount=Decimal("500000.00"),
            payment_date=date(2026, 11, 5),
            center=self.center_a,
        )
        Payment.objects.create(
            enrollment=self.enrollment_a,
            payment_type=PaymentType.CARD,
            amount=Decimal("400000.00"),
            payment_date=date(2026, 12, 5),
            center=self.center_a,
        )

        self.client.force_authenticate(user=self.accountant_a)
        debtors_res = self.client.get(reverse("debtors-list"))
        self.assertEqual(debtors_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(debtors_res.data["results"]), 1)
        row = debtors_res.data["results"][0]
        self.assertEqual(Decimal(row["total_charged"]), Decimal("1400000.00"))
        self.assertEqual(Decimal(row["total_paid"]), Decimal("900000.00"))
        self.assertEqual(Decimal(row["debt"]), Decimal("500000.00"))

        cancel_res = self.client.post(
            reverse("payments-cancel", kwargs={"payment_id": p1.id})
        )
        self.assertEqual(cancel_res.status_code, status.HTTP_200_OK)
        self.assertEqual(cancel_res.data["status"], PaymentStatus.CANCELLED)

        re_cancel = self.client.post(
            reverse("payments-cancel", kwargs={"payment_id": p1.id})
        )
        self.assertEqual(re_cancel.status_code, status.HTTP_400_BAD_REQUEST)

        debtors_after = self.client.get(reverse("debtors-list"))
        self.assertEqual(
            Decimal(debtors_after.data["results"][0]["debt"]),
            Decimal("1000000.00"),
        )

    def test_teacher_forbidden_and_cross_tenant_blocked(self) -> None:
        self.client.force_authenticate(user=self.teacher_a)
        self.assertEqual(
            self.client.get(reverse("debtors-list")).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get(reverse("payments-list-create")).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        payment = Payment.objects.create(
            enrollment=self.enrollment_a,
            payment_type=PaymentType.CASH,
            amount=Decimal("100000.00"),
            payment_date=date(2026, 12, 10),
            center=self.center_a,
        )
        self.client.force_authenticate(user=self.accountant_b)
        res = self.client.post(
            reverse("payments-cancel", kwargs={"payment_id": payment.id})
        )
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)


@pytest.mark.django_db
def test_finance_summary_and_branch_isolation(
    center_factory: Any,
    branch_factory: Any,
    user_factory: Any,
    course_factory: Any,
    group_factory: Any,
    student_factory: Any,
    auth_client: Any,
) -> None:
    center = center_factory()
    own = branch_factory(center=center)
    other = branch_factory(center=center, name="Ikkinchi filial")
    director = user_factory(center=center, branch=own)
    admin = user_factory(center=center, branch=own, role=UserRole.ADMIN)
    course = course_factory(center=center, branch=other)
    group = group_factory(center=center, branch=other, course=course, teacher=director)
    enrollments = [
        Enrollment.objects.create(
            center=center,
            student=student_factory(center=center, branch=other),
            group=group,
            status="active",
            start_date=date(2026, 1, 1),
        )
        for _ in range(25)
    ]
    for enrollment in enrollments:
        Charge.objects.create(
            center=center,
            enrollment=enrollment,
            for_month=date(2026, 1, 1),
            amount=Decimal("1000"),
        )

    data = auth_client(director).get("/api/v1/finance/summary/").json()
    assert data["charge_count"] == 25
    assert Decimal(data["total_charged"]) == Decimal("25000")
    assert Decimal(data["total_debt"]) == Decimal("25000")

    response = auth_client(admin).post(
        "/api/v1/payments/",
        {
            "enrollment_id": str(enrollments[0].id),
            "payment_type": "cash",
            "amount": "1000",
            "payment_date": "2026-01-05",
        },
        format="json",
    )
    assert response.status_code == 403
