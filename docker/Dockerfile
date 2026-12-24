FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# psycopg2 uchun kerakli tizim kutubxonalari
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Xavfsiz non-root foydalanuvchi yaratish
RUN groupadd --system appuser && useradd --system --gid appuser --create-home appuser

# uv ni rasmiy image dan olish
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Bog'liqliklarni o'rnatish (kesh yaxshi ishlashi uchun alohida qatlam)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# Loyiha kodini nusxalash va egasini appuser ga berish
COPY --chown=appuser:appuser . .

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3"]
