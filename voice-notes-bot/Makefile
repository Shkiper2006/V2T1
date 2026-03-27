.PHONY: up down lint test seed

up:
	docker compose up --build

down:
	docker compose down -v

test:
	pytest -q

seed:
	python -m app.seed
