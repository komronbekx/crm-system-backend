from apps.ai.services.client import GeminiClient
from apps.ai.services.constants import LANG_INSTRUCTIONS, TONE_LABELS


class OutreachMessageService:
    def __init__(self, client: GeminiClient) -> None:
        self.client = client

    def generate(
        self,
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
            f"You are an education center administrator. {lang_rule} "
            "Write a ready-to-send, short (2-4 sentences) and natural Telegram/SMS message. "
            "Do not add explanations or extra headings — return only the message text."
        )
        prompt = (
            f"Purpose: {purpose}\n"
            f"Tone: {tone_desc}\n"
            f"Recipient name: {recipient_name}\n"
            f"Additional context: {context_text or 'not provided'}"
        )
        return self.client.generate_text(
            system_instruction=system_instruction,
            contents=[{"role": "user", "parts": [{"text": prompt}]}],
            temperature=0.5,
            max_output_tokens=280,
        )
