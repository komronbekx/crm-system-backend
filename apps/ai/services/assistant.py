import json
from datetime import timedelta
from typing import Any
from uuid import UUID

from django.utils import timezone

from apps.ai.repositories.context_academics import AiAcademicsContextRepository
from apps.ai.repositories.context_finance import AiFinanceContextRepository
from apps.ai.repositories.context_roles import AiRoleContextRepository
from apps.ai.services.client import GeminiClient
from apps.ai.services.constants import LANG_INSTRUCTIONS, SYSTEM_GUIDE
from apps.ai.services.utils import month_bounds
from apps.gamification.services import get_current_month_start
from apps.reports.services.analytics import get_dashboard_analytics
from apps.users.models import CustomUser, UserRole


class AssistantChatService:
    def __init__(
        self,
        client: GeminiClient,
        academics_repo: AiAcademicsContextRepository,
        finance_repo: AiFinanceContextRepository,
        roles_repo: AiRoleContextRepository,
    ) -> None:
        self.client = client
        self.academics_repo = academics_repo
        self.finance_repo = finance_repo
        self.roles_repo = roles_repo

    def _build_context(
        self, actor: CustomUser, branch_id: UUID | None
    ) -> dict[str, Any]:
        today = timezone.localdate()
        curr_start, curr_end, prev_start, prev_end = month_bounds(today)
        month_start_dt = get_current_month_start()
        since_30d = today - timedelta(days=30)
        eff_branch = branch_id if actor.role == UserRole.DIRECTOR else actor.branch_id
        center = actor.center

        ctx: dict[str, Any] = {
            "today": today.isoformat(),
            "current_month": curr_start.strftime("%Y-%m"),
            "prev_month": prev_start.strftime("%Y-%m"),
            "user_name": actor.full_name,
            "role": actor.role,
            "center_name": getattr(center, "name", None),
            "selected_branch_filter": (
                str(eff_branch) if eff_branch else "Barcha filiallar"
            ),
        }
        if center is None or actor.center_id is None:
            return ctx

        if actor.role in (UserRole.DIRECTOR, UserRole.ADMIN, UserRole.ACCOUNTANT):
            analytics = get_dashboard_analytics(actor=actor, branch_id=eff_branch)
            groups, attendance = self.academics_repo.get_groups_and_attendance(
                center, eff_branch, curr_start, curr_end, since_30d
            )
            ctx["branches"] = self.academics_repo.get_branches(actor.center_id)
            ctx["courses"] = self.academics_repo.get_courses(center, eff_branch)
            ctx["groups"] = groups
            ctx["students"] = self.academics_repo.get_students_summary(
                center, eff_branch, curr_start, curr_end
            )
            ctx["attendance_30d"] = attendance
            ctx["gamification"] = self.finance_repo.get_gamification(
                actor.center_id, eff_branch, month_start_dt
            )
            ctx["staff"] = self.finance_repo.get_staff(center, eff_branch)
            ctx["finance"] = self.finance_repo.get_finance(
                center,
                eff_branch,
                curr_start,
                curr_end,
                prev_start,
                prev_end,
                analytics,
            )
            ctx["salaries_current_month"] = self.finance_repo.get_salaries(
                center, eff_branch, curr_start
            )
            ctx["leads_funnel"] = analytics.get("leads_funnel")
            ctx["today_lessons"] = analytics.get("today_lessons", [])
            return ctx

        if actor.role == UserRole.TEACHER:
            ctx.update(
                self.roles_repo.get_teacher_context(
                    actor, center, curr_start, curr_end, since_30d, month_start_dt
                )
            )
        elif actor.role == UserRole.STUDENT:
            ctx.update(self.roles_repo.get_student_context(actor, center))
        return ctx

    def answer(
        self,
        *,
        actor: CustomUser,
        message: str,
        branch_id: UUID | None = None,
        history: list[dict[str, str]] | None = None,
        lang: str = "uz",
    ) -> str:
        context = self._build_context(actor, branch_id)
        lang_rule = LANG_INSTRUCTIONS.get(lang, LANG_INSTRUCTIONS["uz"])
        system_instruction = (
            f"{SYSTEM_GUIDE}\n\n"
            f"Til: {lang_rule}\n\n"
            f"Ichki ma'lumotlar (foydalanuvchiga JSON kalitlarini ko'rsatma):\n"
            f"{json.dumps(context, ensure_ascii=False, default=str)}"
        )
        contents: list[dict[str, Any]] = [
            {
                "role": "model" if item["role"] == "assistant" else "user",
                "parts": [{"text": item["content"]}],
            }
            for item in (history or [])[-8:]
        ]
        contents.append({"role": "user", "parts": [{"text": message}]})
        return self.client.generate_text(
            system_instruction=system_instruction,
            contents=contents,
            temperature=0.55,
            max_output_tokens=1500,
        )
