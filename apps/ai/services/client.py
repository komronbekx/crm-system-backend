import json
import urllib.error
import urllib.request
from typing import Any

from rest_framework.exceptions import APIException, ValidationError

from config.env import env


class AiQuotaExceededError(APIException):
    status_code = 429
    default_detail = (
        "AI bepul kunlik/daqiqalik limiti vaqtincha tugadi. "
        "Birozdan so'ng qayta urinib ko'ring."
    )


class AiUnavailableError(APIException):
    status_code = 502
    default_detail = "AI xizmatiga ulanishda xatolik yuz berdi."


class GeminiClient:
    def generate_text(
        self,
        *,
        system_instruction: str,
        contents: list[dict[str, Any]],
        temperature: float = 0.4,
        max_output_tokens: int = 700,
    ) -> str:
        api_key = env.GEMINI_API_KEY.strip()
        if not api_key:
            raise ValidationError(
                {"detail": "GEMINI_API_KEY .env faylida sozlanmagan."}
            )

        model = env.GEMINI_MODEL.strip() or "gemini-3.5-flash-lite"
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system_instruction}]},
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_output_tokens,
            },
        }
        req = urllib.request.Request(
            url=url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                raise AiQuotaExceededError() from exc
            raise AiUnavailableError() from exc
        except Exception as exc:
            raise AiUnavailableError() from exc

        candidates = body.get("candidates") or []
        if not candidates:
            raise AiUnavailableError("AI javob qaytarmadi.")
        parts = candidates[0].get("content", {}).get("parts") or []
        text = "".join(str(part.get("text", "")) for part in parts).strip()
        if not text:
            raise AiUnavailableError("AI bo'sh javob qaytardi.")
        return text
