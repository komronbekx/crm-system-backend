from .client import generate_text

TONE_LABELS: dict[str, str] = {
    "friendly": "warm, friendly, and sincere",
    "formal": "formal and respectful",
    "urgent": "polite but encouraging prompt action",
}

LANG_INSTRUCTIONS: dict[str, str] = {
    "uz": "Faqat o'zbek tilida (lotin alifbosida)",
    "ru": "Только на русском языке",
    "en": "Only in English",
}


def generate_outreach_message(
    *,
    message_type: str,
    recipient_name: str,
    context_text: str,
    tone: str,
    lang: str = "uz",
) -> str:
    tone_desc = TONE_LABELS.get(tone, "warm and friendly")
    purpose = (
        "invite a new lead to a trial lesson or course enrollment"
        if message_type == "lead"
        else "send a polite reminder about a payment deadline or balance due"
    )
    lang_rule = LANG_INSTRUCTIONS.get(lang, LANG_INSTRUCTIONS["uz"])

    system_instruction = (
        f"You are an education center administrator. {lang_rule}, write a ready-to-send, "
        "short (2-4 sentences) and natural Telegram/SMS message. "
        "Do not add explanations or extra headings — return only the message text."
    )

    prompt = (
        f"Purpose: {purpose}\n"
        f"Tone: {tone_desc}\n"
        f"Recipient name: {recipient_name}\n"
        f"Additional context: {context_text or 'not provided'}"
    )

    return generate_text(
        system_instruction=system_instruction,
        contents=[{"role": "user", "parts": [{"text": prompt}]}],
        temperature=0.5,
        max_output_tokens=280,
    )
