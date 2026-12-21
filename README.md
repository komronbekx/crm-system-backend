# EduCRM — Backend

O'quv markazlari uchun ko'p filialli (multi-tenant) CRM tizimining backend qismi. **Django**, **Django REST Framework** va **PostgreSQL** asosida modular monolith arxitekturada qurilgan.

## Texnologiyalar
- **Python 3.12** & **uv**
- **Django** & **Django REST Framework**
- **PostgreSQL 16**
- **JWT Auth** (`djangorestframework-simplejwt`)
- **OpenAPI / Swagger** (`drf-spectacular`)
- **Pydantic Settings** (`.env` validatsiyasi)
- **Ruff** & **Mypy**
- **Docker** & **GitHub Actions CI**

## Modullar
- `apps/users` — Autentifikatsiya, rollar (`director`, `admin`, `accountant`, `teacher`, `student`), xodimlar va markaz sozlamalari
- `apps/branches` — Filiallar boshqaruvi (`center_id` + `branch_id` izolyatsiyasi)
- `apps/academics` — Kurslar, guruhlar, o'quvchilar, guruhga yozilish (chegirma va holat bilan)
- `apps/attendance` — Darslar, haftalik jadval, avtomatik dars generatsiyasi va davomat
- `apps/finance` — Oylik hisoblar (ommaviy yaratish), to'lovlar, xarajatlar va qarzdorlar
- `apps/leads` — Lidlar voronkasi (Kanban) va o'quvchiga aylantirish
- `apps/reports` — Dashboard KPI, analitika va global qidiruv

## Lokal ishga tushirish (`uv`)

```bash
cp .env.example .env
uv sync --dev
uv run python manage.py makemigraitons
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
