.PHONY: setup lint test build-db query app

setup:
	uv sync

lint:
	uv run ruff check src scripts tests

test:
	uv run pytest -v

build-db:
	uv run python scripts/build_stock_db.py --config configs/insights_app.yaml

query:
	uv run python scripts/run_query.py --config configs/insights_app.yaml

app:
	uv run chainlit run scripts/chainlit_app.py
