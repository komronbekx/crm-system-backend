from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class EnvSettings(BaseSettings):
    DEBUG: bool = False
    SECRET_KEY: SecretStr
    ALLOWED_HOSTS: list[str] = ["localhost", "127.0.0.1"]
    CORS_ALLOWED_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    CSRF_TRUSTED_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    SECURE_SSL_REDIRECT: bool = True
    SECURE_HSTS_SECONDS: int = 31_536_000

    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_ADMIN_CHAT_ID: str = ""

    TELEGRAM_PARENT_BOT_TOKEN: str = ""
    TELEGRAM_PARENT_BOT_USERNAME: str = ""
    TELEGRAM_WEBHOOK_SECRET: str = ""

    TELEGRAM_SUPPORT_BOT_TOKEN: str = ""
    TELEGRAM_SUPPORT_GROUP_ID: int | None = None
    TELEGRAM_SUPPORT_WEBHOOK_SECRET: str = ""

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"

    DEMO_USER_PHONE: str = "+998000000001"

    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: SecretStr
    DB_HOST: str
    DB_PORT: int = 5432

    REDIS_URL: str = "redis://127.0.0.1:6379/0"
    CELERY_BROKER_URL: str = "redis://127.0.0.1:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://127.0.0.1:6379/2"

    @field_validator("TELEGRAM_SUPPORT_GROUP_ID", mode="before")
    @classmethod
    def _empty_group_id_to_none(cls, value: object) -> object:
        if value in ("", "0", 0, None):
            return None
        return value

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


env = EnvSettings()
