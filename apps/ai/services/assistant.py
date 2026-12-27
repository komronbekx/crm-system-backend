import json
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db.models import Count, Q, Sum
from django.utils import timezone

from apps.academics.models import Course, Enrollment, EnrollmentStatus, Group, Student
from apps.attendance.models import Attendance, AttendanceStatus, Lesson
from apps.branches.models import Branch
from apps.finance.models import (
    Charge,
    Expense,
    Payment,
    PaymentStatus,
    PayrollStatus,
    TeacherPayroll,
    TeacherSalarySetting,
)
from apps.gamification.models import PointTransaction
from apps.gamification.services import (
    get_current_month_start,
    get_student_rank,
    get_student_totals,
)
from apps.reports.services.analytics import get_dashboard_analytics
from apps.users.models import CustomUser, UserRole

from .client import generate_text

SYSTEM_GUIDE = """
Sen EduAI — "Edulo" o'quv markazi tizimidagi aqlli, tabiiy va samimiy 
biznes-yordamchisan. Huddi tajribali menejer va tahlilchi kabi ChatGPT/Claude 
uslubida ravon, jonli va tushunarli muloqot qil.

Asosiy qoidalar:
- Tabiiy va insoniy tilda javob ber — qolipga tushgan ("Joriy holatga ko'ra...", 
"Quyidagicha:") robot gaplarni ishlatma.
- Hech qachon texnik JSON kalit nomlarini (`estimated_debt`, `top_debtors`, 
`month_revenue`, `attendance_30d_pct`, `top_students_month` va hokazo) javobga qo'shma.
- Faqat berilgan real ma'lumotlarga tayan, yo'q raqamni o'ylab topma. Agar ro'yxat 
bo'sh bo'lsa yoki summa 0 bo'lsa, buni tabiiy ayt (masalan: "Hozircha qarzdor 
o'quvchi yo'q — hamma to'lovini o'z vaqtida qilgan").
- Summalarni chiroyli yoz: `.00` siz va bo'shliq bilan (masalan, `800 000 so'm`, 
`0 so'm`).
- Hech qachon LaTeX (`$...$`, `\\%`, `\\text{...}`) ishlatma — foiz va sonlarni oddiy matnda yoz (masalan: `50%`).
- Oddiy savolga qisqa va to'g'ri javob ber, chuqurroq tahlil so'ralsa esa raqamlar, 
taqqoslashlar va 1-2 ta amaliy maslahat qo'sh.
- Telefon raqamlar va parollarni hech qachon ko'rsatma.
- Kerak bo'lgandagina Markdown (qalin matn, qisqa ro'yxat yoki jadval) ishlat.
- Tizim bo'limlari: Dashboard (/), Lidlar (/leads), Kurslar (/courses), Guruhlar (
/groups), O'quvchilar (/students), Davomat (/attendance), Moliya (/finance), Maoshlar 
(/salaries), Xabarnomalar (/announcements), Xodimlar (/staff), Filiallar (/branches), 
Sozlamalar (/settings), O'quvchi kabineti (/my-profile).
""".strip()


def _month_bounds(today: date) -> tuple[date, date, date, date]:
    current_start = today.replace(day=1)
    if current_start.month == 12:
        next_start = current_start.replace(year=current_start.year + 1, month=1)
    else:
        next_start = current_start.replace(month=current_start.month + 1)
    current_end = next_start - timedelta(days=1)

    prev_end = current_start - timedelta(days=1)
    prev_start = prev_end.replace(day=1)
    return current_start, current_end, prev_start, prev_end


def _pct(part: int | Decimal, total: int | Decimal) -> float:
    if not total:
        return 0.0
    return round(float(part) / float(total) * 100, 1)


def _format_top_points(qs_rows: Any) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for idx, row in enumerate(qs_rows, start=1):
        result.append(
            {
                "rank": idx,
                "student": str(row["student__full_name"]),
                "points": int(row["total_points"] or 0),
            },
        )
    return result


def _build_role_context(actor: CustomUser, branch_id: UUID | None) -> dict[str, Any]:
    today = timezone.localdate()
    curr_start, curr_end, prev_start, prev_end = _month_bounds(today)
    month_start_dt = get_current_month_start()
    thirty_days_ago = today - timedelta(days=30)

    effective_branch_id = (
        branch_id if actor.role == UserRole.DIRECTOR else actor.branch_id
    )
    center = actor.center
    context: dict[str, Any] = {
        "today": today.isoformat(),
        "current_month": curr_start.strftime("%Y-%m"),
        "prev_month": prev_start.strftime("%Y-%m"),
        "user_name": actor.full_name,
        "role": actor.role,
        "center_name": getattr(center, "name", None),
        "selected_branch_filter": (
            str(effective_branch_id) if effective_branch_id else "Barcha filiallar"
        ),
    }

    if center is None or actor.center_id is None:
        return context

    if actor.role in (UserRole.DIRECTOR, UserRole.ADMIN, UserRole.ACCOUNTANT):
        analytics = get_dashboard_analytics(
            actor=actor,
            branch_id=effective_branch_id,
        )

        # Branches
        branches_qs = Branch.objects.filter(center_id=actor.center_id).order_by("name")
        branches_list = [
            {
                "name": b.name,
                "is_active": bool(getattr(b, "is_active", True)),
            }
            for b in branches_qs[:30]
        ]

        # Courses
        courses_qs = Course.objects.filter(center=center)
        if effective_branch_id is not None:
            courses_qs = courses_qs.filter(branch_id=effective_branch_id)
        courses_list = [
            {
                "title": c.title,
                "price": str(getattr(c, "price", "")) or None,
            }
            for c in courses_qs.order_by("title")[:30]
        ]

        # Groups base queryset
        groups_qs = (
            Group.objects.filter(center=center)
            .select_related("course", "teacher", "branch")
            .annotate(
                active_students=Count(
                    "enrollments",
                    filter=Q(enrollments__status=EnrollmentStatus.ACTIVE),
                ),
            )
        )
        if effective_branch_id is not None:
            groups_qs = groups_qs.filter(branch_id=effective_branch_id)

        # Students & Enrollments
        students_qs = Student.objects.filter(center=center)
        enrollments_qs = Enrollment.objects.filter(center=center)
        if effective_branch_id is not None:
            students_qs = students_qs.filter(branch_id=effective_branch_id)
            enrollments_qs = enrollments_qs.filter(
                group__branch_id=effective_branch_id,
            )

        active_enrollments = enrollments_qs.filter(status=EnrollmentStatus.ACTIVE)

        # Group-level financial aggregations (zero N+1)
        group_charges = {
            row["enrollment__group_id"]: row["s"] or Decimal("0")
            for row in Charge.objects.filter(enrollment__in=enrollments_qs)
            .values("enrollment__group_id")
            .annotate(s=Sum("amount"))
        }
        group_paid_all = {
            row["enrollment__group_id"]: row["s"] or Decimal("0")
            for row in Payment.objects.filter(
                enrollment__in=enrollments_qs,
                status=PaymentStatus.ACTIVE,
            )
            .values("enrollment__group_id")
            .annotate(s=Sum("amount"))
        }
        group_paid_month = {
            row["enrollment__group_id"]: row["s"] or Decimal("0")
            for row in Payment.objects.filter(
                enrollment__in=enrollments_qs,
                status=PaymentStatus.ACTIVE,
                payment_date__range=(curr_start, curr_end),
            )
            .values("enrollment__group_id")
            .annotate(s=Sum("amount"))
        }

        # Group-level lessons & attendance (last 30 days)
        lessons_qs = Lesson.objects.filter(center=center)
        if effective_branch_id is not None:
            lessons_qs = lessons_qs.filter(group__branch_id=effective_branch_id)

        group_lessons_month = {
            row["group_id"]: row["cnt"]
            for row in lessons_qs.filter(lesson_date__range=(curr_start, curr_end))
            .values("group_id")
            .annotate(cnt=Count("id"))
        }

        att_30d_qs = Attendance.objects.filter(
            lesson__center=center,
            lesson__lesson_date__gte=thirty_days_ago,
        )
        if effective_branch_id is not None:
            att_30d_qs = att_30d_qs.filter(lesson__group__branch_id=effective_branch_id)

        group_att_counts: dict[UUID, dict[str, int]] = defaultdict(dict)
        overall_att: dict[str, int] = defaultdict(int)
        for row in att_30d_qs.values("lesson__group_id", "status").annotate(
            cnt=Count("id"),
        ):
            gid = row["lesson__group_id"]
            st = str(row["status"])
            cnt = int(row["cnt"])
            group_att_counts[gid][st] = cnt
            overall_att[st] += cnt

        groups_list = []
        for g in groups_qs.order_by("title")[:40]:
            charged = group_charges.get(g.id, Decimal("0"))
            paid_all = group_paid_all.get(g.id, Decimal("0"))
            paid_month = group_paid_month.get(g.id, Decimal("0"))
            att_map = group_att_counts.get(g.id, {})
            att_total = sum(att_map.values())
            att_present = att_map.get(AttendanceStatus.PRESENT, 0)
            groups_list.append(
                {
                    "title": g.title,
                    "course": g.course.title if g.course_id else None,
                    "teacher": g.teacher.full_name if g.teacher_id else None,
                    "branch": g.branch.name if g.branch is not None else None,
                    "active_students": g.active_students,
                    "month_revenue": str(paid_month),
                    "total_charged": str(charged),
                    "total_paid": str(paid_all),
                    "debt": str(charged - paid_all),
                    "month_lessons": group_lessons_month.get(g.id, 0),
                    "attendance_30d_pct": _pct(att_present, att_total),
                },
            )

        # Students with most unexcused absences in last 30 days (no phone numbers!)
        absent_students_rows = (
            att_30d_qs.filter(status=AttendanceStatus.ABSENT_UNEXCUSED)
            .values("student__full_name", "lesson__group__title")
            .annotate(absences=Count("id"))
            .order_by("-absences")[:10]
        )
        at_risk_attendance = [
            {
                "student": r["student__full_name"],
                "group": r["lesson__group__title"],
                "unexcused_absences_30d": r["absences"],
            }
            for r in absent_students_rows
        ]

        # Gamification / Points leaderboard (month + all-time)
        points_qs = PointTransaction.objects.filter(center_id=actor.center_id)
        if effective_branch_id is not None:
            points_qs = points_qs.filter(student__branch_id=effective_branch_id)
        points_month_qs = points_qs.filter(created_at__gte=month_start_dt)

        top_points_month_rows = (
            points_month_qs.values("student_id", "student__full_name")
            .annotate(total_points=Sum("points"))
            .order_by("-total_points", "student__full_name")[:10]
        )
        top_points_all_rows = (
            points_qs.values("student_id", "student__full_name")
            .annotate(total_points=Sum("points"))
            .order_by("-total_points", "student__full_name")[:10]
        )
        total_points_month = int(
            points_month_qs.aggregate(s=Sum("points"))["s"] or 0,
        )
        total_points_all = int(
            points_qs.aggregate(s=Sum("points"))["s"] or 0,
        )

        # Finance summary (all-time + current month vs previous month)
        total_charged = Charge.objects.filter(enrollment__in=enrollments_qs).aggregate(
            s=Sum("amount"),
        )["s"] or Decimal("0")
        total_paid = Payment.objects.filter(
            enrollment__in=enrollments_qs,
            status=PaymentStatus.ACTIVE,
        ).aggregate(s=Sum("amount"))["s"] or Decimal("0")
        month_revenue = Payment.objects.filter(
            enrollment__in=enrollments_qs,
            status=PaymentStatus.ACTIVE,
            payment_date__range=(curr_start, curr_end),
        ).aggregate(s=Sum("amount"))["s"] or Decimal("0")
        prev_month_revenue = Payment.objects.filter(
            enrollment__in=enrollments_qs,
            status=PaymentStatus.ACTIVE,
            payment_date__range=(prev_start, prev_end),
        ).aggregate(s=Sum("amount"))["s"] or Decimal("0")

        # Expenses (all-time + current month by category)
        expenses_qs = Expense.objects.filter(center=center)
        if effective_branch_id is not None:
            expenses_qs = expenses_qs.filter(branch_id=effective_branch_id)
        total_expenses = expenses_qs.aggregate(s=Sum("amount"))["s"] or Decimal("0")
        month_expenses_qs = expenses_qs.filter(
            expense_date__range=(curr_start, curr_end),
        )
        month_expenses = month_expenses_qs.aggregate(s=Sum("amount"))["s"] or Decimal(
            "0",
        )
        month_expenses_by_category = {
            str(row["category"]): str(row["s"] or Decimal("0"))
            for row in month_expenses_qs.values("category").annotate(s=Sum("amount"))
        }
        month_net_profit = month_revenue - month_expenses

        # Teacher Salaries (current month payrolls + rates)
        payrolls_qs = TeacherPayroll.objects.filter(
            center=center,
            for_month=curr_start,
        ).select_related("teacher")
        if effective_branch_id is not None:
            payrolls_qs = payrolls_qs.filter(
                Q(teacher__branch_id=effective_branch_id)
                | Q(teacher__groups__branch_id=effective_branch_id),
            ).distinct()

        payroll_list = [
            {
                "teacher": p.teacher.full_name,
                "salary_type": str(p.salary_type),
                "rate": str(p.rate),
                "lessons_count": p.lessons_count,
                "group_payments_sum": str(p.payments_sum),
                "amount": str(p.amount),
                "status": str(p.status),
            }
            for p in payrolls_qs.order_by("-amount")[:30]
        ]
        payroll_total = sum((p.amount for p in payrolls_qs), Decimal("0"))
        payroll_paid = sum(
            (p.amount for p in payrolls_qs if p.status == PayrollStatus.PAID),
            Decimal("0"),
        )

        salary_settings_qs = TeacherSalarySetting.objects.filter(
            center=center,
        ).select_related("teacher")
        if effective_branch_id is not None:
            salary_settings_qs = salary_settings_qs.filter(
                teacher__branch_id=effective_branch_id,
            )
        salary_rates = [
            {
                "teacher": s.teacher.full_name,
                "salary_type": str(s.salary_type),
                "rate": str(s.rate),
            }
            for s in salary_settings_qs[:30]
        ]

        # Staff by role
        staff_qs = CustomUser.objects.filter(center=center, is_active=True).exclude(
            role=UserRole.STUDENT,
        )
        if effective_branch_id is not None:
            staff_qs = staff_qs.filter(
                Q(branch_id=effective_branch_id) | Q(role=UserRole.DIRECTOR),
            )
        role_counts = {
            row["role"]: row["cnt"]
            for row in staff_qs.values("role").annotate(cnt=Count("id"))
        }

        # Overall attendance 30d
        overall_att_total = sum(overall_att.values())
        overall_att_present = overall_att.get(AttendanceStatus.PRESENT, 0)

        context["branches"] = {
            "total": branches_qs.count(),
            "list": branches_list,
        }
        context["courses"] = {
            "total": courses_qs.count(),
            "list": courses_list,
        }
        context["groups"] = {
            "total": groups_qs.count(),
            "list": groups_list,
        }
        context["students"] = {
            "total": students_qs.count(),
            "active_enrollments": active_enrollments.count(),
            "telegram_linked": students_qs.filter(
                telegram_chat_id__isnull=False,
            ).count(),
            "new_this_month": students_qs.filter(
                created_at__date__range=(curr_start, curr_end),
            ).count(),
        }
        context["attendance_30d"] = {
            "total_records": overall_att_total,
            "by_status": dict(overall_att),
            "attendance_pct": _pct(overall_att_present, overall_att_total),
            "most_absent_students": at_risk_attendance,
        }
        context["gamification"] = {
            "total_points_awarded_month": total_points_month,
            "total_points_awarded_all_time": total_points_all,
            "top_students_month": _format_top_points(top_points_month_rows),
            "top_students_all_time": _format_top_points(top_points_all_rows),
        }
        context["staff"] = {
            "total": staff_qs.count(),
            "by_role": role_counts,
        }
        context["finance"] = {
            "month_revenue": str(month_revenue),
            "prev_month_revenue": str(prev_month_revenue),
            "month_expenses": str(month_expenses),
            "month_expenses_by_category": month_expenses_by_category,
            "month_net_profit": str(month_net_profit),
            "month_margin_pct": _pct(month_net_profit, month_revenue),
            "all_time_charged": str(total_charged),
            "all_time_paid": str(total_paid),
            "all_time_expenses": str(total_expenses),
            "estimated_debt": str(total_charged - total_paid),
            "revenue_trend": analytics.get("revenue_trend"),
            "top_debtors": analytics.get("top_debtors", [])[:15],
        }
        context["salaries_current_month"] = {
            "total_amount": str(payroll_total),
            "paid_amount": str(payroll_paid),
            "pending_amount": str(payroll_total - payroll_paid),
            "payrolls": payroll_list,
            "configured_rates": salary_rates,
        }
        context["leads_funnel"] = analytics.get("leads_funnel")
        context["today_lessons"] = analytics.get("today_lessons", [])
        return context

    if actor.role == UserRole.TEACHER:
        groups_qs = (
            Group.objects.filter(center=center, teacher=actor)
            .select_related("course", "branch")
            .annotate(
                active_students=Count(
                    "enrollments",
                    filter=Q(enrollments__status=EnrollmentStatus.ACTIVE),
                ),
            )
        )
        group_ids = list(groups_qs.values_list("id", flat=True))
        lessons_month = (
            Lesson.objects.filter(
                center=center,
                group_id__in=group_ids,
                lesson_date__range=(curr_start, curr_end),
            )
            .values("group_id")
            .annotate(cnt=Count("id"))
        )
        lessons_map = {row["group_id"]: row["cnt"] for row in lessons_month}

        att_qs = Attendance.objects.filter(
            lesson__center=center,
            lesson__group_id__in=group_ids,
            lesson__lesson_date__gte=thirty_days_ago,
        )
        teacher_att_map: dict[UUID, dict[str, int]] = defaultdict(dict)
        for row in att_qs.values("lesson__group_id", "status").annotate(
            cnt=Count("id"),
        ):
            teacher_att_map[row["lesson__group_id"]][str(row["status"])] = int(
                row["cnt"],
            )

        teacher_points_qs = PointTransaction.objects.filter(
            center_id=actor.center_id,
            group_id__in=group_ids,
        )
        teacher_top_month_rows = (
            teacher_points_qs.filter(created_at__gte=month_start_dt)
            .values("student_id", "student__full_name")
            .annotate(total_points=Sum("points"))
            .order_by("-total_points", "student__full_name")[:10]
        )
        teacher_top_all_rows = (
            teacher_points_qs.values("student_id", "student__full_name")
            .annotate(total_points=Sum("points"))
            .order_by("-total_points", "student__full_name")[:10]
        )

        context["teacher_groups"] = [
            {
                "title": g.title,
                "course": g.course.title if g.course_id else None,
                "branch": g.branch.name if g.branch is not None else None,
                "active_students": g.active_students,
                "month_lessons": lessons_map.get(g.id, 0),
                "attendance_30d_pct": _pct(
                    teacher_att_map.get(g.id, {}).get(AttendanceStatus.PRESENT, 0),
                    sum(teacher_att_map.get(g.id, {}).values()),
                ),
            }
            for g in groups_qs[:20]
        ]
        context["teacher_top_students_month"] = _format_top_points(
            teacher_top_month_rows,
        )
        context["teacher_top_students_all_time"] = _format_top_points(
            teacher_top_all_rows,
        )
        context["active_students"] = Enrollment.objects.filter(
            center=center,
            group__teacher=actor,
            status=EnrollmentStatus.ACTIVE,
        ).count()

        my_payroll = TeacherPayroll.objects.filter(
            center=center,
            teacher=actor,
            for_month=curr_start,
        ).first()
        if my_payroll is not None:
            context["my_salary_current_month"] = {
                "salary_type": str(my_payroll.salary_type),
                "rate": str(my_payroll.rate),
                "lessons_count": my_payroll.lessons_count,
                "group_payments_sum": str(my_payroll.payments_sum),
                "amount": str(my_payroll.amount),
                "status": str(my_payroll.status),
            }
        return context

    if actor.role == UserRole.STUDENT:
        student = getattr(actor, "student_profile", None)
        if student is not None:
            enrollments = Enrollment.objects.filter(
                student=student,
                center=center,
            ).select_related("group", "group__course")
            total_charged = Charge.objects.filter(enrollment__in=enrollments).aggregate(
                s=Sum("amount"),
            )["s"] or Decimal("0")
            total_paid = Payment.objects.filter(
                enrollment__in=enrollments,
                status=PaymentStatus.ACTIVE,
            ).aggregate(s=Sum("amount"))["s"] or Decimal("0")
            att_total = Attendance.objects.filter(student=student).count()
            att_present = Attendance.objects.filter(
                student=student,
                status=AttendanceStatus.PRESENT,
            ).count()
            st_month_points, st_all_points = get_student_totals(
                center_id=actor.center_id,
                student_id=student.id,
            )
            st_month_rank = get_student_rank(
                center_id=actor.center_id,
                student_id=student.id,
                period="month",
            )
            st_all_rank = get_student_rank(
                center_id=actor.center_id,
                student_id=student.id,
                period="all",
            )
            context["student_summary"] = {
                "groups": [
                    {
                        "title": e.group.title,
                        "course": e.group.course.title if e.group.course_id else None,
                        "status": e.status,
                    }
                    for e in enrollments[:10]
                ],
                "total_charged": str(total_charged),
                "total_paid": str(total_paid),
                "debt": str(total_charged - total_paid),
                "attendance_total": att_total,
                "attendance_present": att_present,
                "attendance_pct": _pct(att_present, att_total),
                "points_this_month": st_month_points,
                "points_all_time": st_all_points,
                "rank_this_month": st_month_rank,
                "rank_all_time": st_all_rank,
            }
        return context

    return context


LANG_INSTRUCTIONS: dict[str, str] = {
    "uz": "Faqat o'zbek tilida (lotin alifbosida) javob ber.",
    "ru": "Отвечай только на русском языке.",
    "en": "Respond only in English.",
}


def answer_assistant_chat(
    *,
    actor: CustomUser,
    message: str,
    branch_id: UUID | None = None,
    history: list[dict[str, str]] | None = None,
    lang: str = "uz",
) -> str:
    context = _build_role_context(actor, branch_id)
    lang_rule = LANG_INSTRUCTIONS.get(lang, LANG_INSTRUCTIONS["uz"])
    system_instruction = (
        f"{SYSTEM_GUIDE}\n\n"
        f"Til: {lang_rule}\n\n"
        f"Ichki ma'lumotlar (foydalanuvchiga JSON kalitlarini ko'rsatma):\n"
        f"{json.dumps(context, ensure_ascii=False, default=str)}"
    )

    contents: list[dict[str, Any]] = []
    for item in (history or [])[-8:]:
        role = "model" if item["role"] == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": item["content"]}]})

    contents.append({"role": "user", "parts": [{"text": message}]})

    return generate_text(
        system_instruction=system_instruction,
        contents=contents,
        temperature=0.55,
        max_output_tokens=1500,
    )
