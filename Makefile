.PHONY: install dev test lint format typecheck docker-up docker-down demo clean ts-test ts-typecheck

install:
	pip install -e ../shared-core
	pip install -r requirements.txt
	npm install

dev:
	python src/main.py

test:
	pytest
	npm test

ts-test:
	npx vitest run

ts-typecheck:
	npx tsc --noEmit

lint:
	ruff check .

format:
	ruff format .

typecheck:
	pyright src/

docker-up:
	docker compose up -d

docker-down:
	docker compose down

demo:
	npx tsx examples/run_demo.ts

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
	find . -type d -name "node_modules" -exec rm -rf {} +
	find . -type d -name "dist" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
