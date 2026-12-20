from datetime import date, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce, TruncMonth
from django.utils import timezone

from apps.academics.models import Enrollment
from apps.attendance.models import Lesson
from apps.finance.models import Charge, Payment
from apps.leads.models import Lead
from apps.users.models import CustomUser, UserRole

UZ_MONTHS = (
    "Yan",
    "Fev",
    "Mar",
    "Apr",
    "May",
    "Iyn",
    "Iyl",
    "Avg",
    "Sen",
    "Okt",
    "Noy",
    "Dek",
)


def _resolve_branch_id(*, actor: CustomUser, branch_id: UUID | None) -> UUID | None:
    if actor.role == UserRole.DIRECTOR:
        return branch_id
    return actor.branch_id


def _shift_month(d: date, months_delta: int) -> date:
    month_index = (d.month - 1) + months_delta
    year = d.year + month_index // 12
    month = month_index % 12 + 1
    return date(year, month, 1)


def get_dashboard_analytics(
    *,
    actor: CustomUser,
    branch_id: UUID | None = None,
) -> dict[str, Any]:
    effective_branch_id = _resolve_branch_id(actor=actor, branch_id=branch_id)
    center = actor.center
    today = timezone.localdate()

    # 1. Oxirgi 6 oylik daromad dinamikasi
    start_month = _shift_month(today, -5)
    payments_qs = Payment.objects.filter(
        center=center,
        status="active",
        payment_date__gte=start_month,
    )
    if effective_branch_id is not None:
        payments_qs = payments_qs.filter(
            enrollment__group__branch_id=effective_branch_id
        )

    monthly_rows = (
        payments_qs.annotate(month=TruncMonth("payment_date"))
        .values("month")
        .annotate(
            cash=Coalesce(
                Sum("amount", filter=Q(payment_type="cash")),
                Decimal("0.00"),
            ),
            card=Coalesce(
                Sum("amount", filter=Q(payment_type="card")),
                Decimal("0.00"),
            ),
        )
    )

    monthly_map: dict[tuple[int, int], tuple[Decimal, Decimal]] = {}
    for row in monthly_rows:
        m = row["month"]
        monthly_map[(m.year, m.month)] = (row["cash"], row["card"])

    revenue_trend: list[dict[str, Any]] = []
    for i in range(6):
        m_date = _shift_month(start_month, i)
        cash_val, card_val = monthly_map.get(
            (m_date.year, m_date.month),
            (Decimal("0.00"), Decimal("0.00")),
        )
        revenue_trend.append(
            {
                "month": f"{m_date.year}-{m_date.month:02d}",
                "label": f"{UZ_MONTHS[m_date.month - 1]}",
                "cash": cash_val,
                "card": card_val,
                "total": cash_val + card_val,
            }
        )

    # 2. Lidlar voronkasi
    leads_qs = Lead.objects.filter(center=center)
    if effective_branch_id is not None:
        leads_qs = leads_qs.filter(branch_id=effective_branch_id)

    lead_counts_raw = leads_qs.values("status").annotate(cnt=Count("id"))
    lead_counts = {row["status"]: row["cnt"] for row in lead_counts_raw}

    new_cnt = lead_counts.get("new", 0)
    contacted_cnt = lead_counts.get("contacted", 0)
    trial_cnt = lead_counts.get("trial", 0)
    enrolled_cnt = lead_counts.get("enrolled", 0)
    lost_cnt = lead_counts.get("lost", 0)
    total_leads = new_cnt + contacted_cnt + trial_cnt + enrolled_cnt + lost_cnt
    conversion_rate = (
        round((enrolled_cnt / total_leads) * 100, 1) if total_leads > 0 else 0.0
    )

    leads_funnel = {
        "total": total_leads,
        "new": new_cnt,
        "contacted": contacted_cnt,
        "trial": trial_cnt,
        "enrolled": enrolled_cnt,
        "lost": lost_cnt,
        "conversion_rate": conversion_rate,
    }

    # 3. Bugungi darslar
    lessons_qs = (
        Lesson.objects.filter(center=center, lesson_date=today)
        .select_related("group", "group__course", "group__teacher")
        .order_by("start_time")
    )
    if effective_branch_id is not None:
        lessons_qs = lessons_qs.filter(group__branch_id=effective_branch_id)

    today_lessons = [
        {
            "id": lesson.id,
            "group_id": lesson.group_id,
            "group_title": lesson.group.title,
            "course_title": lesson.group.course.title,
            "teacher_name": lesson.group.teacher.full_name,
            "start_time": lesson.start_time.strftime("%H:%M"),
            "end_time": lesson.end_time.strftime("%H:%M"),
        }
        for lesson in lessons_qs[:8]
    ]

    # 4. Top 5 qarzdorlar (Cartesian xatosiz ikkita alohida agregatsiya)
    charges_qs = Charge.objects.filter(center=center)
    all_payments_qs = Payment.objects.filter(center=center, status="active")
    if effective_branch_id is not None:
        charges_qs = charges_qs.filter(
            enrollment__group__branch_id=effective_branch_id
        )
        all_payments_qs = all_payments_qs.filter(
            enrollment__group__branch_id=effective_branch_id
        )

    charges_map = {
        row["enrollment_id"]: row["total"]
        for row in charges_qs.values("enrollment_id").annotate(
            total=Coalesce(Sum("amount"), Decimal("0.00"))
        )
    }
    payments_map = {
        row["enrollment_id"]: row["total"]
        for row in all_payments_qs.values("enrollment_id").annotate(
            total=Coalesce(Sum("amount"), Decimal("0.00"))
        )
    }

    debt_pairs: list[tuple[UUID, Decimal]] = []
    for enrollment_id, charged in charges_map.items():
        paid = payments_map.get(enrollment_id, Decimal("0.00"))
        debt = charged - paid
        if debt > Decimal("0.00"):
            debt_pairs.append((enrollment_id, debt))

    debt_pairs.sort(key=lambda item: item[1], reverse=True)
    top_pairs = debt_pairs[:5]
    top_ids = [item[0] for item in top_pairs]

    enrollments_map = {
        e.id: e
        for e in Enrollment.objects.filter(id__in=top_ids).select_related(
            "student", "group"
        )
    }

    top_debtors: list[dict[str, Any]] = []
    for enrollment_id, debt_amount in top_pairs:
        enrollment = enrollments_map.get(enrollment_id)
        if not enrollment:
            continue
        top_debtors.append(
            {
                "enrollment_id": enrollment.id,
                "student_id": enrollment.student_id,
                "student_name": enrollment.student.full_name,
                "group_id": enrollment.group_id,
                "group_title": enrollment.group.title,
                "debt_amount": debt_amount,
            }
        )

    # Unused import guard: keep timedelta handy if needed later
    _ = timedelta

    return {
        "revenue_trend": revenue_trend,
        "leads_funnel": leads_funnel,
        "today_lessons": today_lessons,
        "top_debtors": top_debtors,
    }
