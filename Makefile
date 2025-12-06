.PHONY: help setup run test clean migrate lint format

help:
	@echo "TEZIS-SUM Bot - Available commands:"
	@echo ""
	@echo "  make setup    - Setup project (venv, dependencies, database)"
	@echo "  make run      - Run the bot"
	@echo "  make test     - Run tests"
	@echo "  make migrate  - Create new database migration"
	@echo "  make upgrade  - Apply database migrations"
	@echo "  make lint     - Run linters (ruff, mypy)"
	@echo "  make format   - Format code with black"
	@echo "  make clean    - Clean temporary files"
	@echo ""

setup:
	@echo "🚀 Setting up TEZIS-SUM..."
	@chmod +x setup.sh
	@./setup.sh

run:
	@echo "▶️  Starting bot..."
	@python run.py

test:
	@echo "🧪 Running tests..."
	@pytest -v --cov=bot --cov-report=term-missing

migrate:
	@echo "📝 Creating new migration..."
	@read -p "Migration message: " msg; \
	alembic revision --autogenerate -m "$$msg"

upgrade:
	@echo "⬆️  Applying migrations..."
	@alembic upgrade head

lint:
	@echo "🔍 Running linters..."
	@ruff check bot/
	@mypy bot/

format:
	@echo "✨ Formatting code..."
	@black bot/ tests/
	@ruff check --fix bot/

clean:
	@echo "🧹 Cleaning up..."
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete
	@find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@rm -rf htmlcov/ .coverage
	@echo "✅ Cleanup complete"
