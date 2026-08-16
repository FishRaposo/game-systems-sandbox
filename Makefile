.PHONY: install dev test lint format format-check typecheck docker-up docker-down demo clean ts-test ts-typecheck migrate migrate-sql wheel scan evidence frontend-ci frontend-e2e verify verify-browser

install:
	python -m pip install -e ".[dev]"
	npm ci
	cd frontend && npm ci

dev:
	python -m uvicorn src.main:app --reload --port 8000

test:
	python -m pytest -q
	npm test

migrate:
	python -m alembic upgrade head

ts-test:
	npm test

ts-typecheck:
	npm run typecheck

lint:
	python -m ruff check src tests examples

format:
	python -m ruff format src tests examples

format-check:
	python -m ruff format --check src tests examples

typecheck:
	python -m pyright src/

docker-up:
	docker compose up -d

docker-down:
	docker compose down

demo:
	npx tsx examples/run_demo.ts

evidence:
	python scripts/portfolio_demo.py
	python scripts/verify_portfolio_evidence.py

migrate-sql:
	python -m alembic upgrade head --sql

wheel:
	python -m pip wheel --no-deps --wheel-dir build/wheel .

scan:
	python scripts/check_release_contracts.py

frontend-ci:
	cd frontend && npm ci && npm run lint && npm test && npx tsc --noEmit && npm run build

frontend-e2e:
	cd frontend && npm ci && npx playwright install chromium && npm run test:e2e

verify: lint format-check typecheck test ts-typecheck ts-test wheel migrate migrate-sql scan evidence frontend-ci

verify-browser: frontend-e2e

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
	find . -type d -name "node_modules" -exec rm -rf {} +
	find . -type d -name "dist" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
