from .client import generate_text

TONE_LABELS = {
    "friendly": "iliq, do'stona va samimiy",
    "formal": "rasmiy, hurmat bilan",
    "urgent": "xushmuomala, lekin tezkor chora ko'rishga undovchi",
}


def generate_outreach_message(
    *,
    message_type: str,
    recipient_name: str,
    context_text: str,
    tone: str,
) -> str:
    tone_desc = TONE_LABELS.get(tone, "iliq, do'stona")
    purpose = (
        "yangi lidni sinov darsiga yoki kursga yozilishga taklif qilish"
        if message_type == "lead"
        else "to'lov muddati yoki qarzdorlik bo'yicha muloyim eslatma yuborish"
    )

    system_instruction = (
        "Sen o'quv markazi administratorisan. Faqat o'zbek tilida Telegram/SMS "
        "uchun tayyor, qisqa (2-4 gap) va tabiiy xabar matnini yoz. "
        "Izoh yoki qo'shimcha sarlavha qo'shma — faqat yuborishga tayyor matnni qaytar."
    )

    prompt = (
        f"Maqsad: {purpose}\n"
        f"Ohang: {tone_desc}\n"
        f"Qabul qiluvchi ismi: {recipient_name}\n"
        f"Qo'shimcha ma'lumot: {context_text or 'berilmagan'}"
    )

    return generate_text(
        system_instruction=system_instruction,
        contents=[{"role": "user", "parts": [{"text": prompt}]}],
        temperature=0.5,
        max_output_tokens=280,
    )
