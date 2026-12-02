# Stage 1 and 2 targets. Later stages add rules, train, graph and evaluate.
.PHONY: setup data validate-data ingest labels prepare-data test lint format typecheck check

setup:  ## install dependencies into .venv
	uv sync

data:  ## download the HI-Small files into data/raw (skips unchanged files), validate, then ingest
	uv run python -m mule_detection.source.download
	$(MAKE) validate-data
	$(MAKE) ingest

validate-data:  ## run validation checks on the raw files
	uv run python -m mule_detection.source.validate

ingest:  ## ingest the raw transactions into data/interim/ingested_transactions.parquet
	uv run python -m mule_detection.source.ingest

labels:  ## build the account and transaction labels into data/processed
	uv run python -m mule_detection.evaluation.account_labels
	uv run python -m mule_detection.evaluation.transaction_labels

prepare-data:  ## prepare the raw transactions into data/interim/transactions.parquet
	uv run python -m mule_detection.source.prepare_transactions

test:  ## run the test suite
	uv run pytest

lint:  ## check code style
	uv run ruff check src tests

format:  ## reformat code in place
	uv run ruff format src tests

typecheck:  ## type-check the package
	uv run mypy

check:  ## everything CI runs: format check, lint, type check, tests
	uv run ruff format --check src tests
	$(MAKE) lint
	$(MAKE) typecheck
	$(MAKE) test
