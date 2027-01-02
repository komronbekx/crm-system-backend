from dataclasses import dataclass
from datetime import date, time, timedelta
from decimal import Decimal
from typing import Any
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db import models, transaction
from django.utils import timezone

from apps.academics.models import Course, Enrollment, Group, Student
from apps.attendance.models.attendance import Attendance
from apps.attendance.models.lesson import Lesson
from apps.branches.models import Branch
from apps.finance.models import Charge, Payment
from apps.leads.models import Lead
from apps.users.models.center import Center, PlanType

STUDENT_NAMES: tuple[str, ...] = (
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
)

LESSON_TIMES: tuple[tuple[time, time], ...] = (
    (time(9, 0), time(10, 30)),
    (time(14, 0), time(16, 0)),
    (time(18, 0), time(20, 0)),
)

# 4 past lessons, 1 today, 1 upcoming
LESSON_DAY_OFFSETS: tuple[int, ...] = (-9, -7, -4, -2, 0, 2)


@dataclass(frozen=True)
class LeadSpec:
    full_name: str
    status: str
    sources: tuple[str, ...]
    course: Course
    branch: Branch
    note: str


def _resolve_choice(
    model: type[models.Model], field_name: str, *candidates: str
) -> str:
    """Return the first candidate that exists in the field choices, or fail loudly."""
    choices = getattr(model._meta.get_field(field_name), "choices", None) or []
    values = {str(value).lower(): str(value) for value, _ in choices}
    for candidate in candidates:
        if candidate.lower() in values:
            return values[candidate.lower()]
    raise ValueError(
        f"{model.__name__}.{field_name}: none of {candidates} found. "
        f"Available: {list(values.values())}"
    )


def _month_start(today: date, months_ago: int) -> date:
    years, month_index = divmod(today.year * 12 + today.month - 1 - months_ago, 12)
    return date(years, month_index + 1, 1)


def _create_user(
    *, phone_number: str, full_name: str, role: str, center: Center, branch: Branch
) -> Any:
    user_model = get_user_model()
    user = user_model(
        phone_number=phone_number,
        full_name=full_name,
        role=_resolve_choice(user_model, "role", role),
        center=center,
        branch=branch,
        is_active=True,
    )
    user.set_unusable_password()
    user.save()
    return user


def _create_students(
    center: Center, groups: list[Group], today: date, phone_seed: int
) -> dict[Any, list[Student]]:
    """Create students with enrollments, monthly charges and payments."""
    active_enrollment = _resolve_choice(Enrollment, "status", "active")
    cash = _resolve_choice(Payment, "payment_type", "cash")
    card = _resolve_choice(Payment, "payment_type", "card")
    active_payment = _resolve_choice(Payment, "status", "active")

    group_students: dict[Any, list[Student]] = {group.id: [] for group in groups}

    for idx, full_name in enumerate(STUDENT_NAMES):
        group = groups[idx % len(groups)]
        student = Student.objects.create(
            center=center,
            branch=group.branch,
            full_name=full_name,
            phone_number=f"+99890{(phone_seed + idx) % 10_000_000:07d}",
        )
        group_students[group.id].append(student)

        months = 4 - (idx % 2)
        has_discount = is_indebted = idx % 5 == 0
        discount = Decimal("100000") if has_discount else Decimal("0")
        enrollment = Enrollment.objects.create(
            center=center,
            student=student,
            group=group,
            status=active_enrollment,
            discount=discount,
            discount_note="Aksiya" if has_discount else "",
            start_date=_month_start(today, months - 1),
        )
        fee = group.course.price - discount

        for month_offset in range(months):
            month = _month_start(today, month_offset)
            Charge.objects.create(
                enrollment=enrollment,
                center=center,
                for_month=month,
                amount=fee,
                description=f"{group.course.title} — {month:%Y-%m}",
            )
            if is_indebted and month_offset == 0:
                continue
            Payment.objects.create(
                enrollment=enrollment,
                center=center,
                payment_type=cash if (idx + month_offset) % 3 else card,
                amount=fee,
                payment_date=min(month + timedelta(days=4 + idx % 10), today),
                status=active_payment,
            )

    return group_students


def _create_lessons(
    center: Center,
    groups: list[Group],
    group_students: dict[Any, list[Student]],
    today: date,
) -> None:
    """Create lessons and mark attendance for the past ones."""
    present = _resolve_choice(Attendance, "status", "present")
    excused = _resolve_choice(Attendance, "status", "absent_excused")
    unexcused = _resolve_choice(Attendance, "status", "absent_unexcused")

    for group_idx, group in enumerate(groups):
        start_time, end_time = LESSON_TIMES[group_idx % len(LESSON_TIMES)]

        for lesson_idx, offset in enumerate(LESSON_DAY_OFFSETS):
            lesson = Lesson.objects.create(
                center=center,
                group=group,
                lesson_date=today + timedelta(days=offset),
                start_time=start_time,
                end_time=end_time,
            )
            if offset >= 0:
                continue

            for student_idx, student in enumerate(group_students[group.id]):
                pattern = (group_idx + lesson_idx + student_idx) % 10
                status = {0: unexcused, 4: excused}.get(pattern, present)
                Attendance.objects.create(
                    center=center, student=student, lesson=lesson, status=status
                )
                # Award points only to 1 student per group (3 total) so the
                # Top-3 widget shows a clean podium without stretching the KPI row.
                if status != present or student_idx != 0:
                    continue

                center.point_transactions.create(
                    student=student,
                    group=group,
                    lesson=lesson,
                    points=5,
                    reason="attendance",
                    awarded_by=group.teacher,
                )
                if offset == LESSON_DAY_OFFSETS[3]:
                    center.point_transactions.create(
                        student=student,
                        group=group,
                        lesson=lesson,
                        points=(group_idx + 1) * 3,
                        reason="activity",
                        awarded_by=group.teacher,
                    )


def _create_leads(center: Center, specs: list[LeadSpec], phone_seed: int) -> None:
    for idx, spec in enumerate(specs):
        Lead.objects.create(
            center=center,
            branch=spec.branch,
            course=spec.course,
            full_name=spec.full_name,
            phone_number=f"+99891{(phone_seed + idx) % 10_000_000:07d}",
            status=_resolve_choice(Lead, "status", spec.status),
            source=_resolve_choice(Lead, "source", *spec.sources),
            note=spec.note,
        )


@transaction.atomic
def create_demo_workspace() -> Any:
    """Create an isolated temporary demo center with sample data and return its director."""
    today = timezone.localdate()
    tag = uuid4().hex[:6]
    # Unique numeric suffix for the +998XXXXXXXXX phone format
    phone_seed = uuid4().int % 8_999_999 + 1_000_000

    center = Center.objects.create(
        name=f"Demo Academy #{tag.upper()}", is_demo=True, plan=PlanType.PRO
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

    director = _create_user(
        phone_number=f"+99888{phone_seed:07d}",
        full_name="Demo Direktor",
        role="director",
        center=center,
        branch=main_branch,
    )
    teacher = _create_user(
        phone_number=f"+99889{phone_seed:07d}",
        full_name="Bekzod Alimov",
        role="teacher",
        center=center,
        branch=main_branch,
    )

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
    python_course = Course.objects.create(
        center=center,
        branch=main_branch,
        title="Python Backend",
        description="Django va PostgreSQL",
        price=Decimal("1200000"),
    )

    groups = [
        Group.objects.create(
            center=center,
            branch=course.branch,
            course=course,
            teacher=teacher,
            title=title,
        )
        for course, title in (
            (ielts, "IELTS-701"),
            (frontend, "Frontend-12"),
            (python_course, "Python-08"),
        )
    ]

    group_students = _create_students(center, groups, today, phone_seed)
    _create_lessons(center, groups, group_students, today)

    call_sources = ("telegram",)
    _create_leads(
        center,
        [
            LeadSpec(
                "Alisher Navoiy",
                "new",
                ("instagram",),
                ielts,
                main_branch,
                "Kechki guruhga qiziqyapti",
            ),
            LeadSpec(
                "Sarvinoz Karimova",
                "new",
                ("telegram",),
                frontend,
                chilonzor,
                "Boshlang'ich daraja",
            ),
            LeadSpec(
                "Sirojiddin Xolikov",
                "contacted",
                call_sources,
                python_course,
                main_branch,
                "Ertaga qayta qo'ng'iroq",
            ),
            LeadSpec(
                "Guli Safarova",
                "trial",
                ("website",),
                ielts,
                main_branch,
                "Sinov darsiga yozilgan",
            ),
            LeadSpec(
                "Rustamjon Vohidov",
                "trial",
                ("walk_in",),
                frontend,
                chilonzor,
                "Noutbuki bilan keladi",
            ),
            LeadSpec(
                "Shavkat Zokirov",
                "enrolled",
                ("referral",),
                ielts,
                main_branch,
                "To'lov qildi",
            ),
            LeadSpec(
                "Dostonbek Erkinov",
                "lost",
                ("instagram",),
                frontend,
                chilonzor,
                "Vaqt mos kelmadi",
            ),
        ],
        phone_seed,
    )

    return director
