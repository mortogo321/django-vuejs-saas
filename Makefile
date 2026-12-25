.PHONY: setup lint test backend frontend up down admin smoke

setup:
	cd server && uv sync --locked
	cd frontend && bun install --frozen-lockfile

lint:
	cd server && uv run ruff check . && uv run ruff format --check .
	cd frontend && bun run lint && bun run typecheck

# The tests use a database of their own
test:
	docker compose up --wait db redis
	cd server && uv run pytest
	cd frontend && bun run test

# To work on the code, run "make backend" and "make frontend" in two terminals
backend:
	docker compose up --wait db redis
	cd server && uv run manage.py migrate
	cd server && DEBUG=True uv run manage.py runserver

frontend:
	cd frontend && bun run dev

up:
	docker compose up --build --wait

down:
	docker compose down

admin:
	docker compose exec backend python manage.py createsuperuser

# Needs the running stack: make up
smoke:
	cd server && uv run pytest smoke.py
