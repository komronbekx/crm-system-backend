import json
from uuid import UUID

from apps.reports.services.analytics import get_dashboard_analytics
from apps.users.models import CustomUser

from .client import generate_text


def generate_dashboard_insights(
    *,
    actor: CustomUser,
    branch_id: UUID | None = None,
) -> str:
    analytics = get_dashboard_analytics(actor=actor, branch_id=branch_id)
    safe_payload = {
        "revenue_trend": analytics.get("revenue_trend", []),
        "leads_funnel": analytics.get("leads_funnel", {}),
        "today_lessons_count": len(analytics.get("today_lessons", [])),
        "top_debtors_count": len(analytics.get("top_debtors", [])),
        "top_debt_amounts": [
            str(d.get("debt_amount", 0)) for d in analytics.get("top_debtors", [])
        ],
    }

    system_instruction = (
        "Sen o'quv markazi uchun biznes-tahlilchisan. Faqat o'zbek tilida, "
        "lo'nda va amaliy yoz. Hech qanday raqam o'ylab topma. "
        "Format: 1) 1-2 gaplik umumiy xulosa, 2) 3 ta qisqa amaliy tavsiya ('- ' bilan)."
    )

    prompt = (
        "Quyidagi dashboard analitika ma'lumotlarini tahlil qilib ber:\n"
        f"{json.dumps(safe_payload, ensure_ascii=False, default=str)}"
    )

    return generate_text(
        system_instruction=system_instruction,
        contents=[{"role": "user", "parts": [{"text": prompt}]}],
        temperature=0.3,
        max_output_tokens=500,
    )
