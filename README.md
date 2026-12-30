# Edulo — Backend

O'quv markazlari uchun ko'p filialli (multi-tenant) CRM tizimining backend qismi. **Django**, **Django REST Framework** va **PostgreSQL** asosida modular monolith va qatlamli arxitekturada qurilgan.

## Texnologiyalar
- **Python 3.12** & **uv**
- **Django** & **Django REST Framework**
- **PostgreSQL 16** & **Redis 7**
- **Celery** & **Celery Beat** (fon vazifalari va jadval asosidagi eslatmalar)
- **JWT Auth** (`djangorestframework-simplejwt`)
- **OpenAPI / Swagger** (`drf-spectacular`)
- **Gemini AI** & **Telegram Bot API**
- **Pydantic Settings** (`.env` validatsiyasi)
- **Ruff**, **Mypy** & **Pytest**
- **Docker** & **GitHub Actions CI**

## Arxitektura
Har bir modul yagona qatlamli tuzilmaga amal qiladi:
`models/` → `repositories/` → `services/` → `serializers/` → `views/` + `containers.py` (DI factory).

## Modullar
- `apps/core` — Health check, demo workspace/so'rovlar, obuna limitlari va `BaseRepository`
- `apps/users` — Autentifikatsiya, rollar (`director`, `admin`, `accountant`, `teacher`, `student`), xodimlar va markaz sozlamalari
- `apps/branches` — Filiallar boshqaruvi (`center_id` + `branch_id` izolyatsiyasi)
- `apps/academics` — Kurslar, guruhlar, o'quvchilar, guruhga yozilish (chegirma va holat bilan)
- `apps/attendance` — Darslar, haftalik jadval, avtomatik dars generatsiyasi va davomat
- `apps/finance` — Oylik hisoblar (ommaviy yaratish), to'lovlar, xarajatlar, maoshlar va qarzdorlar
- `apps/leads` — Lidlar voronkasi (Kanban), ochiq ariza formasi/webhook va o'quvchiga aylantirish
- `apps/reports` — Dashboard KPI, analitika va global qidiruv
- `apps/ai` — EduAI yordamchisi, dashboard tahlillari, xabar va ota-onalar hisobotini yaratish
- `apps/notifications` — Ichki bildirishnomalar, kampaniyalar va Telegram botlar (ota-ona / support)
- `apps/gamification` — Ballar tizimi, reyting va tarix

## Lokal ishga tushirish (`uv`)

```bash
cp .env.example .env
uv sync --dev
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
