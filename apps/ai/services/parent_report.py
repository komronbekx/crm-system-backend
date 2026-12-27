import json
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from django.db.models import Count, Sum

from apps.academics.models import Enrollment, EnrollmentStatus, Student
from apps.attendance.models import Attendance, AttendanceStatus
from apps.finance.models import Charge, Payment, PaymentStatus

from .client import generate_text

LANG_RULES: dict[str, str] = {
    "uz": "Faqat o'zbek tilida (lotin alifbosida) yoz.",
    "ru": "Пиши только на русском языке.",
    "en": "Write only in English.",
}


def parse_month(month_str: str) -> tuple[date, date]:
    parts = month_str.split("-")
    if len(parts) != 2:
        raise ValueError("Oy formati YYYY-MM bo'lishi kerak.")
    year, month = int(parts[0]), int(parts[1])
    if month < 1 or month > 12:
        raise ValueError("Oy 1 dan 12 gacha bo'lishi kerak.")
    start = date(year, month, 1)
    next_start = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    end = next_start - timedelta(days=1)
    return start, end


def generate_parent_monthly_report(
    *,
    student: Student,
    month_str: str,
    lang: str = "uz",
) -> str:
    start, end = parse_month(month_str)
    center = student.center
    center_name = getattr(center, "name", "Edulo")

    enrollments = Enrollment.objects.filter(
        student=student,
        center=center,
    ).select_related("group", "group__course")

    active_groups = [
        f"{e.group.title} ({e.group.course.title})"
        if e.group.course_id
        else e.group.title
        for e in enrollments
        if e.status == EnrollmentStatus.ACTIVE
    ]

    att_rows = (
        Attendance.objects.filter(
            student=student,
            lesson__center=center,
            lesson__lesson_date__range=(start, end),
        )
        .values("status")
        .annotate(cnt=Count("id"))
    )
    att_counts: dict[str, int] = {str(r["status"]): int(r["cnt"]) for r in att_rows}
    att_total = sum(att_counts.values())
    att_present = att_counts.get(AttendanceStatus.PRESENT, 0)
    att_unexcused = att_counts.get(AttendanceStatus.ABSENT_UNEXCUSED, 0)
    att_pct = round(att_present / att_total * 100, 1) if att_total else 0.0

    total_charged = Charge.objects.filter(enrollment__in=enrollments).aggregate(
        s=Sum("amount"),
    )["s"] or Decimal("0")
    total_paid = Payment.objects.filter(
        enrollment__in=enrollments,
        status=PaymentStatus.ACTIVE,
    ).aggregate(s=Sum("amount"))["s"] or Decimal("0")
    month_paid = Payment.objects.filter(
        enrollment__in=enrollments,
        status=PaymentStatus.ACTIVE,
        payment_date__range=(start, end),
    ).aggregate(s=Sum("amount"))["s"] or Decimal("0")
    debt = total_charged - total_paid

    payload: dict[str, Any] = {
        "center_name": center_name,
        "student_name": student.full_name,
        "month": month_str,
        "active_groups": active_groups,
        "attendance_total_lessons": att_total,
        "attendance_present": att_present,
        "attendance_unexcused_absent": att_unexcused,
        "attendance_pct": att_pct,
        "paid_this_month_uzs": int(month_paid),
        "remaining_debt_uzs": int(debt) if debt > Decimal("0") else 0,
    }

    lang_rule = LANG_RULES.get(lang, LANG_RULES["uz"])
    system_instruction = (
        f"Sen {center_name} o'quv markazi administratori sifatida o'quvchining "
        "ota-onasiga oylik qisqa va samimiy hisobot xati yozasan.\n"
        f"{lang_rule}\n"
        "Qoidalar:\n"
        "- Faqat berilgan real ma'lumotlardan foydalan, yo'q raqamni o'ylab topma.\n"
        "- 3-5 ta tabiiy, iliq va hurmatli gap yoz.\n"
        "- Texnik kalit nomlari, Markdown yulduzchalari (`**`) va LaTeX (`$...$`) ishlatma — "
        "toza Telegram matni bo'lsin.\n"
        "- Agar qarzdorlik bo'lsa muloyim eslat, 0 bo'lsa to'lov o'z vaqtida qilinganini ayt.\n"
        "- Faqat xabar matnining o'zini qaytar, ortiqcha izoh qo'shma."
    )

    return generate_text(
        system_instruction=system_instruction,
        contents=[
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Quyidagi o'quvchi ma'lumotlari asosida ota-onasiga "
                            f"oylik xulosa yoz:\n{json.dumps(payload, ensure_ascii=False)}"
                        ),
                    },
                ],
            },
        ],
        temperature=0.5,
        max_output_tokens=450,
    )
