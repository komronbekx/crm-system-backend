import html
import json
import logging
from decimal import Decimal
from urllib import error, request

from config.env import env

logger = logging.getLogger(__name__)


def _format_uzs(amount: Decimal) -> str:
    return f"{int(amount):,}".replace(",", " ") + " so'm"


class TelegramParentService:
    TIMEOUT_SECONDS = 10

    def __init__(self, bot_token: str | None = None) -> None:
        self._bot_token = (
            bot_token if bot_token is not None else env.TELEGRAM_PARENT_BOT_TOKEN
        ).strip()

    @property
    def is_configured(self) -> bool:
        return bool(self._bot_token)

    def build_connect_link(self, token: str) -> str | None:
        username = env.TELEGRAM_PARENT_BOT_USERNAME.strip().lstrip("@")
        if not username or not token:
            return None
        return f"https://t.me/{username}?start={token}"

    def send_message(self, chat_id: int, text: str) -> bool:
        if not self.is_configured:
            logger.warning(
                "TELEGRAM_PARENT_BOT_TOKEN sozlanmagan, xabar yuborilmadi."
            )
            return False

        url = f"https://api.telegram.org/bot{self._bot_token}/sendMessage"
        payload = json.dumps(
            {
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            }
        ).encode("utf-8")

        req = request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=self.TIMEOUT_SECONDS) as resp:
                return int(resp.status) == 200
        except error.HTTPError as exc:
            logger.warning(
                "Telegram API xatosi (chat_id=%s, status=%s): %s",
                chat_id,
                exc.code,
                exc.read().decode("utf-8", errors="ignore"),
            )
            return False
        except error.URLError as exc:
            logger.warning("Telegram ulanish xatosi (chat_id=%s): %s", chat_id, exc)
            return False

    def send_absence_alert(
        self,
        *,
        chat_id: int,
        student_name: str,
        group_title: str,
        lesson_date: str,
        start_time: str,
        center_name: str,
    ) -> bool:
        text = (
            f"<b>Darsga kelmaganlik haqida xabar</b>\n\n"
            f"Hurmatli ota-ona, <b>{html.escape(student_name)}</b> "
            f"bugungi darsda qatnashmadi.\n\n"
            f"<b>Markaz:</b> {html.escape(center_name)}\n"
            f"<b>Guruh:</b> {html.escape(group_title)}\n"
            f"<b>Sana:</b> {html.escape(lesson_date)}\n"
            f"<b>Vaqt:</b> {html.escape(start_time)}\n"
            f"<b>Holat:</b> Sababsiz kelmadi"
        )
        return self.send_message(chat_id=chat_id, text=text)

    def send_payment_receipt(
        self,
        *,
        chat_id: int,
        student_name: str,
        group_title: str,
        amount: Decimal,
        payment_type_label: str,
        payment_date: str,
        center_name: str,
        remaining_debt: Decimal | None = None,
    ) -> bool:
        lines = [
            "<b>Elektron to'lov cheki</b>",
            "",
            f"<b>Markaz:</b> {html.escape(center_name)}",
            f"<b>O'quvchi:</b> {html.escape(student_name)}",
            f"<b>Guruh:</b> {html.escape(group_title)}",
            f"<b>Summa:</b> {_format_uzs(amount)}",
            f"<b>To'lov turi:</b> {html.escape(payment_type_label)}",
            f"<b>Sana:</b> {html.escape(payment_date)}",
        ]
        if remaining_debt is not None:
            if remaining_debt > Decimal("0"):
                lines.append(f"<b>Qolgan qarz:</b> {_format_uzs(remaining_debt)}")
            else:
                lines.append("<b>Qolgan qarz:</b> 0 so'm (to'liq to'langan)")
        lines.append("\nTo'lovingiz uchun rahmat!")
        return self.send_message(chat_id=chat_id, text="\n".join(lines))

    def send_debt_reminder(
        self,
        *,
        chat_id: int,
        student_name: str,
        total_debt: Decimal,
        center_name: str,
    ) -> bool:
        text = (
            f"<b>To'lov eslatmasi</b>\n\n"
            f"Hurmatli ota-ona, <b>{html.escape(student_name)}</b> uchun "
            f"<b>{html.escape(center_name)}</b> markazida to'lanmagan qarz mavjud.\n\n"
            f"<b>Jami qarz:</b> {_format_uzs(total_debt)}\n\n"
            f"Iltimos, qulay vaqtda to'lovni amalga oshiring. "
            f"Agar to'lov qilgan bo'lsangiz, ushbu xabarni e'tiborsiz qoldiring."
        )
        return self.send_message(chat_id=chat_id, text=text)
