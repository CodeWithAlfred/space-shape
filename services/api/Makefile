.PHONY: install test lint format migrate seed run

install:
	pip install -e ".[dev]"

test:
	pytest -q

lint:
	ruff check src tests migrations
	ruff format --check src tests migrations

format:
	ruff check --fix src tests migrations
	ruff format src tests migrations

migrate:
	alembic upgrade head

seed:
	space-api seed-dev

run:
	uvicorn space_shape_api.main:app --reload
