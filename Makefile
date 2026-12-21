COMPOSE := docker compose -f docker/docker-compose.yaml

.PHONY: install run migrate makemigrations superuser check lint format typecheck up down logs build

install:
	uv sync --dev

run:
	uv run python manage.py runserver

migrate:
	uv run python manage.py migrate

makemigrations:
	uv run python manage.py makemigrations

superuser:
	uv run python manage.py createsuperuser

check:
	uv run python manage.py check

lint:
	uv run ruff check .

format:
	uv run ruff format .

typecheck:
	uv run mypy apps config

# Docker buyruqlari
up:
	$(COMPOSE) up -d --build

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f backend

build:
	$(COMPOSE) build
