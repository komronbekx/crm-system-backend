import json
from typing import Any
from uuid import UUID

from django.db.models import Count, Q, Sum

from apps.academics.models import Course, Enrollment, EnrollmentStatus, Group, Student
from apps.attendance.models import Attendance, AttendanceStatus
from apps.branches.models import Branch
from apps.finance.models import Charge, Payment, PaymentStatus
from apps.reports.services.analytics import get_dashboard_analytics
from apps.users.models import CustomUser, UserRole

from .client import generate_text

SYSTEM_GUIDE = """
Sen EduAI — EduCRM o'quv markazi boshqaruv tizimining rasmiy aqlli yordamchisisisan (
HEMIS AI uslubida).
Qoidalar:
- FAniq, samimiy va lo'nda javob ber.
- Faqat senga berilgan JSON kontekstdagi real ma'lumotlardan foydalan. Ma'lumot 
bo'lmasa, o'ylab topma.
- Telefon raqamlar va parollarni hech qachon ko'rsatma.
- Ro'yxatlar va raqamlarni tartibli Markdown (sarlavha, qalin matn, nuqtali ro'yxat) 
bilan chiqar.
- Tizim bo'limlari:
  - Dashboard (/) — umumiy ko'rsatkichlar, daromad dinamikasi, AI tahlilchi
  - Lidlar (/leads) — qabul voronkasi (Yangi, Bog'lanildi, Sinov darsida, O'quvchiga 
  aylandi, Rad etildi)
  - Kurslar (/courses) — markazdagi kurslar ro'yxati va narxlari
  - Guruhlar (/groups) — guruhlar, o'qituvchilar va o'quvchilar biriktiruvi
  - O'quvchilar (/students) — o'quvchilar bazasi va profillari
  - Davomat (/attendance) — darslar va davomat jurnali
  - Moliya (/finance) — qarzdorlar, to'lovlar, oylik hisoblar, xarajatlar
  - Xodimlar (/staff) — direktor, admin, buxgalter, o'qituvchilar
  - Filiallar (/branches) — markaz filiallari boshqaruvi (faqat direktor)
  - Sozlamalar (/settings) — profil, parol, mavzu
  - O'quvchi kabineti (/my-profile) — o'quvchining shaxsiy guruhlari, to'lovlari va 
  davomati
""".strip()


def _build_role_context(actor: CustomUser, branch_id: UUID | None) -> dict[str, Any]:
    effective_branch_id = (
        branch_id if actor.role == UserRole.DIRECTOR else actor.branch_id
    )
    center = actor.center
    context: dict[str, Any] = {
        "user_name": actor.full_name,
        "role": actor.role,
        "center_name": getattr(center, "name", None),
        "selected_branch_filter": str(effective_branch_id)
        if effective_branch_id
        else "Barcha filiallar",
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

        # Groups (with teacher and active students count)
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
        groups_list = [
            {
                "title": g.title,
                "course": g.course.title if g.course_id else None,
                "teacher": g.teacher.full_name if g.teacher_id else None,
                "branch": g.branch.name if g.branch is not None else None,
                "active_students": g.active_students,
            }
            for g in groups_qs.order_by("title")[:30]
        ]

        # Students & Enrollments
        students_qs = Student.objects.filter(center=center)
        enrollments_qs = Enrollment.objects.filter(center=center)
        if effective_branch_id is not None:
            students_qs = students_qs.filter(branch_id=effective_branch_id)
            enrollments_qs = enrollments_qs.filter(
                group__branch_id=effective_branch_id,
            )

        active_enrollments = enrollments_qs.filter(status=EnrollmentStatus.ACTIVE)

        # Finance summary (all-time in scope)
        total_charged = (
            Charge.objects.filter(enrollment__in=enrollments_qs).aggregate(
                s=Sum("amount"),
            )["s"]
            or 0
        )
        total_paid = (
            Payment.objects.filter(
                enrollment__in=enrollments_qs,
                status=PaymentStatus.ACTIVE,
            ).aggregate(s=Sum("amount"))["s"]
            or 0
        )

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
        }
        context["staff"] = {
            "total": staff_qs.count(),
            "by_role": role_counts,
        }
        context["finance"] = {
            "total_charged": str(total_charged),
            "total_paid": str(total_paid),
            "estimated_debt": str(total_charged - total_paid),
            "revenue_trend": analytics.get("revenue_trend"),
            "top_debtors": analytics.get("top_debtors", [])[:10],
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
        context["teacher_groups"] = [
            {
                "title": g.title,
                "course": g.course.title if g.course_id else None,
                "branch": g.branch.name if g.branch is not None else None,
                "active_students": g.active_students,
            }
            for g in groups_qs[:20]
        ]
        context["active_students"] = Enrollment.objects.filter(
            center=center,
            group__teacher=actor,
            status=EnrollmentStatus.ACTIVE,
        ).count()
        return context

    if actor.role == UserRole.STUDENT:
        student = getattr(actor, "student_profile", None)
        if student is not None:
            enrollments = Enrollment.objects.filter(
                student=student,
                center=center,
            ).select_related("group", "group__course")
            total_charged = (
                Charge.objects.filter(enrollment__in=enrollments).aggregate(
                    s=Sum("amount"),
                )["s"]
                or 0
            )
            total_paid = (
                Payment.objects.filter(
                    enrollment__in=enrollments,
                    status=PaymentStatus.ACTIVE,
                ).aggregate(s=Sum("amount"))["s"]
                or 0
            )
            att_total = Attendance.objects.filter(student=student).count()
            att_present = Attendance.objects.filter(
                student=student,
                status=AttendanceStatus.PRESENT,
            ).count()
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
        f"Til qoidasi / Language rule: {lang_rule}\n\n"
        f"Foydalanuvchiga ruxsat etilgan joriy ma'lumotlar (JSON):\n"
        f"{json.dumps(context, ensure_ascii=False, default=str)}"
    )

    contents: list[dict[str, Any]] = []
    for item in (history or [])[-6:]:
        role = "model" if item["role"] == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": item["content"]}]})

    contents.append({"role": "user", "parts": [{"text": message}]})

    return generate_text(
        system_instruction=system_instruction,
        contents=contents,
        temperature=0.35,
        max_output_tokens=1000,
    )
