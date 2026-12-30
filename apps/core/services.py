import html

from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.management.commands.seed_demo import create_demo_workspace
from apps.notifications.telegram import send_telegram_message

from .repositories import HealthRepository


class HealthService:
    def __init__(self, health_repo: HealthRepository) -> None:
        self.health_repo = health_repo

    def get_system_health(self) -> tuple[dict[str, str], int]:
        is_db_ok = self.health_repo.check_database()
        if is_db_ok:
            return {"status": "ok"}, 200
        return {"status": "error"}, 503


class DemoService:
    def submit_demo_request(
        self,
        *,
        name: str,
        center_name: str,
        phone_number: str,
        plan: str,
        comment: str = "",
    ) -> None:
        clean_comment = comment.strip()
        text = (
            "<b>🚀 Yangi Edulo so'rovi!</b>\n\n"
            f"<b>Ism:</b> {html.escape(name)}\n"
            f"<b>Markaz:</b> {html.escape(center_name)}\n"
            f"<b>Telefon:</b> {html.escape(phone_number)}\n"
            f"<b>Tarif:</b> {html.escape(plan)}"
        )
        if clean_comment:
            text += f"\n<b>Izoh:</b> {html.escape(clean_comment)}"
        send_telegram_message(text)

    def create_demo_tokens(self) -> dict[str, str]:
        director = create_demo_workspace()
        refresh = RefreshToken.for_user(director)
        return {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }
