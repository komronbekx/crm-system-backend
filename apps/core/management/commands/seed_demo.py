from datetime import date, time, timedelta
from decimal import Decimal
from typing import Any
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db import transaction

from apps.academics.models import Course, Enrollment, Group, Student
from apps.attendance.models.attendance import Attendance
from apps.attendance.models.lesson import Lesson
from apps.branches.models import Branch
from apps.finance.models import Charge, Payment
from apps.leads.models import Lead
from apps.users.models.center import Center, PlanType


def _resolve_choice(model: type[Any], field_name: str, preferred: str) -> str:
    choices = model._meta.get_field(field_name).choices or []
    pref_lower = preferred.lower()
    for val, _ in choices:
        if str(val).lower() == pref_lower:
            return str(val)
    return str(choices[0][0]) if choices else preferred


def _month_start(today: date, months_ago: int) -> date:
    year = today.year
    month = today.month - months_ago
    while month <= 0:
        month += 12
        year -= 1
    return date(year, month, 1)


@transaction.atomic
def create_demo_workspace() -> Any:
    """Create an isolated temporary demo center with sample data and return its director."""
    user_model = get_user_model()
    today = date.today()
    tag = uuid4().hex[:6]
    # Unique numeric suffix for +99899XXXXXXX phone format
    num = int(uuid4().int % 8999999 + 1000000)

    director_role = _resolve_choice(user_model, "role", "director")
    teacher_role = _resolve_choice(user_model, "role", "teacher")
    active_enrollment = _resolve_choice(Enrollment, "status", "active")
    cash_type = _resolve_choice(Payment, "payment_type", "cash")
    card_type = _resolve_choice(Payment, "payment_type", "card")
    active_payment = _resolve_choice(Payment, "status", "active")

    present_status = _resolve_choice(Attendance, "status", "present")
    excused_status = _resolve_choice(Attendance, "status", "absent_excused")
    unexcused_status = _resolve_choice(Attendance, "status", "absent_unexcused")

    center = Center.objects.create(
        name=f"Demo Academy #{tag.upper()}",
        is_demo=True,
        plan=PlanType.PRO,
    )

    main_branch = Branch.objects.create(
        center_id=center.id,
        name="Asosiy filial",
        address="Toshkent sh., Shayxontohur t.",
        phone_number="+998712000101",
    )
    chilonzor = Branch.objects.create(
        center_id=center.id,
        name="Chilonzor filiali",
        address="Toshkent sh., Chilonzor t.",
        phone_number="+998712000102",
    )

    director = user_model.objects.create(
        phone_number=f"+99888{num:07d}",
        full_name="Demo Direktor",
        role=director_role,
        center=center,
        branch=main_branch,
        is_active=True,
    )
    director.set_unusable_password()
    director.save(update_fields=["password"])

    teacher = user_model.objects.create(
        phone_number=f"+99889{num:07d}",
        full_name="Bekzod Alimov",
        role=teacher_role,
        center=center,
        branch=main_branch,
        is_active=True,
    )
    teacher.set_unusable_password()
    teacher.save(update_fields=["password"])

    ielts = Course.objects.create(
        center=center,
        branch=main_branch,
        title="IELTS Intensive",
        description="Tezkor IELTS tayyorlov",
        price=Decimal("900000"),
    )
    frontend = Course.objects.create(
        center=center,
        branch=chilonzor,
        title="Frontend React",
        description="React va TypeScript",
        price=Decimal("1100000"),
    )
    python_c = Course.objects.create(
        center=center,
        branch=main_branch,
        title="Python Backend",
        description="Django va PostgreSQL",
        price=Decimal("1200000"),
    )

    groups = [
        Group.objects.create(
            center=center,
            branch=main_branch,
            course=ielts,
            teacher=teacher,
            title="IELTS-701",
        ),
        Group.objects.create(
            center=center,
            branch=chilonzor,
            course=frontend,
            teacher=teacher,
            title="Frontend-12",
        ),
        Group.objects.create(
            center=center,
            branch=main_branch,
            course=python_c,
            teacher=teacher,
            title="Python-08",
        ),
    ]

    names = [
        "Malika Karimova",
        "Jasur Toshmatov",
        "Diyora Rashidova",
        "Shoxrux Ergashev",
        "Zarina Yusupova",
        "Umidjon Xolmatov",
        "Madina Sobirova",
        "Azizbek Raximov",
        "Sevara Nematova",
        "Bobur Ismoilov",
        "Nigora Abdullayeva",
        "Farruh Qo'chqorov",
    ]

    group_students: dict[Any, list[Student]] = {g.id: [] for g in groups}

    for idx, full_name in enumerate(names):
        group = groups[idx % len(groups)]
        student = Student.objects.create(
            center=center,
            branch=group.branch,
            full_name=full_name,
            phone_number=f"+99890{(num + idx) % 10000000:07d}",
        )
        group_students[group.id].append(student)

        months = 4 - (idx % 2)
        enrollment = Enrollment.objects.create(
            center=center,
            student=student,
            group=group,
            status=active_enrollment,
            discount=Decimal("100000") if idx % 5 == 0 else Decimal("0"),
            discount_note="Aksiya" if idx % 5 == 0 else "",
            start_date=_month_start(today, months - 1),
        )
        fee = group.course.price - enrollment.discount
        is_indebted = idx % 5 == 0

        for m_offset in range(months):
            m_date = _month_start(today, m_offset)
            Charge.objects.create(
                enrollment=enrollment,
                center=center,
                for_month=m_date,
                amount=fee,
                description=f"{group.course.title} — {m_date:%Y-%m}",
            )
            if is_indebted and m_offset == 0:
                continue
            Payment.objects.create(
                enrollment=enrollment,
                center=center,
                payment_type=cash_type if (idx + m_offset) % 3 != 0 else card_type,
                amount=fee,
                payment_date=min(m_date + timedelta(days=4 + (idx % 10)), today),
                status=active_payment,
            )

    # Sample lessons & attendance (4 past, 1 today, 1 upcoming per group)
    group_times = [
        (time(9, 0), time(10, 30)),
        (time(14, 0), time(16, 0)),
        (time(18, 0), time(20, 0)),
    ]
    day_offsets = [-9, -7, -4, -2, 0, 2]

    for g_idx, group in enumerate(groups):
        start_t, end_t = group_times[g_idx % len(group_times)]
        students_in_group = group_students[group.id]

        for l_idx, offset in enumerate(day_offsets):
            lesson = Lesson.objects.create(
                center=center,
                group=group,
                lesson_date=today + timedelta(days=offset),
                start_time=start_t,
                end_time=end_t,
            )
            # Mark attendance for past lessons (keeps today/upcoming ready to demo)
            if offset < 0:
                for s_idx, student in enumerate(students_in_group):
                    pattern = (g_idx + l_idx + s_idx) % 10
                    if pattern == 0:
                        att_status = unexcused_status
                    elif pattern == 4:
                        att_status = excused_status
                    else:
                        att_status = present_status

                    Attendance.objects.create(
                        center=center,
                        student=student,
                        lesson=lesson,
                        status=att_status,
                    )

    lead_specs = [
        (
            "Alisher Navoiy",
            "new",
            "instagram",
            ielts,
            main_branch,
            "Kechki guruhga qiziqyapti",
        ),
        (
            "Sarvinoz Karimova",
            "new",
            "telegram",
            frontend,
            chilonzor,
            "Boshlang'ich daraja",
        ),
        (
            "Sirojiddin Xolikov",
            "contacted",
            "call",
            python_c,
            main_branch,
            "Ertaga qayta qo'ng'iroq",
        ),
        (
            "Guli Safarova",
            "trial",
            "website",
            ielts,
            main_branch,
            "Sinov darsiga yozilgan",
        ),
        (
            "Rustamjon Vohidov",
            "trial",
            "walk_in",
            frontend,
            chilonzor,
            "Noutbuki bilan keladi",
        ),
        ("Shavkat Zokirov", "enrolled", "referral", ielts, main_branch, "To'lov qildi"),
        (
            "Dostonbek Erkinov",
            "lost",
            "instagram",
            frontend,
            chilonzor,
            "Vaqt mos kelmadi",
        ),
    ]
    for idx, (name, raw_st, raw_src, course, branch, note) in enumerate(lead_specs):
        Lead.objects.create(
            center=center,
            branch=branch,
            course=course,
            full_name=name,
            phone_number=f"+99891{(num + idx) % 10000000:07d}",
            status=_resolve_choice(Lead, "status", raw_st),
            source=_resolve_choice(Lead, "source", raw_src),
            note=note,
        )

    return director
