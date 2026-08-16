.PHONY: install dev test lint format typecheck docker-up docker-down demo clean ts-test ts-typecheck migrate evidence

install:
	pip install -e ".[dev]"
	npm install

dev:
	python -m uvicorn src.main:app --reload --port 8000

test:
	pytest
	npm test

migrate:
	alembic upgrade head

ts-test:
	npx vitest run

ts-typecheck:
	npx tsc --noEmit

lint:
	ruff check src tests examples

format:
	ruff format src tests examples

typecheck:
	pyright src/

docker-up:
	docker compose up -d

docker-down:
	docker compose down

demo:
	npx tsx examples/run_demo.ts

evidence:
	python scripts/portfolio_demo.py
	python scripts/verify_portfolio_evidence.py

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
	find . -type d -name "node_modules" -exec rm -rf {} +
	find . -type d -name "dist" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
