import json
from datetime import date, timedelta

from apps.academics.models import Student
from apps.ai.repositories.parent_report import ParentReportRepository
from apps.ai.services.client import GeminiClient
from apps.ai.services.constants import LANG_INSTRUCTIONS


def parse_month(month_str: str) -> tuple[date, date]:
    parts = month_str.split("-")
    if len(parts) != 2:
        raise ValueError("Oy formati YYYY-MM bo'lishi kerak.")
    year, month = int(parts[0]), int(parts[1])
    if month < 1 or month > 12:
        raise ValueError("Oy 1 dan 12 gacha bo'lishi kerak.")
    start = date(year, month, 1)
    next_start = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, next_start - timedelta(days=1)


class ParentReportService:
    def __init__(
        self,
        repository: ParentReportRepository,
        client: GeminiClient,
    ) -> None:
        self.repository = repository
        self.client = client

    def generate(
        self,
        *,
        student: Student,
        month_str: str,
        lang: str = "uz",
    ) -> str:
        start, end = parse_month(month_str)
        payload = self.repository.get_monthly_payload(
            student=student, month_str=month_str, start=start, end=end
        )
        center_name = payload["center_name"]
        lang_rule = LANG_INSTRUCTIONS.get(lang, LANG_INSTRUCTIONS["uz"])
        system_instruction = (
            f"Sen {center_name} o'quv markazi administratori sifatida o'quvchining "
            "ota-onasiga oylik qisqa va samimiy hisobot xati yozasan.\n"
            f"{lang_rule}\n"
            "Qoidalar:\n"
            "- Faqat berilgan real ma'lumotlardan foydalan, yo'q raqamni o'ylab topma.\n"
            "- 3-5 ta tabiiy, iliq va hurmatli gap yoz.\n"
            "- Texnik kalit nomlari, Markdown yulduzchalari (`**`) va LaTeX (`$...$`) ishlatma — toza Telegram matni bo'lsin.\n"
            "- Agar qarzdorlik bo'lsa muloyim eslat, 0 bo'lsa to'lov o'z vaqtida qilinganini ayt.\n"
            "- Faqat xabar matnining o'zini qaytar, ortiqcha izoh qo'shma."
        )
        prompt = (
            "Quyidagi o'quvchi ma'lumotlari asosida ota-onasiga oylik xulosa yoz:\n"
            f"{json.dumps(payload, ensure_ascii=False)}"
        )
        return self.client.generate_text(
            system_instruction=system_instruction,
            contents=[{"role": "user", "parts": [{"text": prompt}]}],
            temperature=0.5,
            max_output_tokens=450,
        )
