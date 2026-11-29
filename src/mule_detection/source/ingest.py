"""Ingest the raw transactions once: give each its transaction ID and store it as written (P1).

The rule is in `docs/transaction_preparation_guide.md` (P1); the reasoning is in
`docs/decisions.md` ("Key transactions once at ingestion"). Tests are in `tests/test_ingest.py`.

Ingestion checks the raw file's hash and row count against their expected values, assigns each
transaction its `transaction_id`, and publishes the ingested transactions with the raw file's
hash in the file's metadata. Once the typed loader reads the ingested transactions, it will be
the only place transaction IDs are assigned.
Run with `python -m mule_detection.source.ingest`.
"""

import logging
from pathlib import Path

import pandas as pd

from mule_detection.source import load
from mule_detection.source.download import sha256
from mule_detection.source.ingested_transactions_contract import IngestedTransactionsContract
from mule_detection.utils.config import load_config, repo_path
from mule_detection.utils.publish import publish

__all__ = ["SOURCE_HASH_KEY", "ingest_transactions", "load_ingested_transactions", "main"]

logger = logging.getLogger(__name__)

# The file-metadata key under which the ingested transactions record the raw file's hash.
SOURCE_HASH_KEY = "source_sha256"


def ingest_transactions(raw: pd.DataFrame, source_hash: str) -> pd.DataFrame:
    """P1: `raw` with each row's `transaction_id` first, and the raw file's hash recorded.

    `raw` is the raw transactions as `load.load_raw_transactions` returns them: every field as
    text, named by position, in file order. The fields are not changed.
    """
    ingested = raw.copy()
    ingested.insert(0, "transaction_id", load.transaction_ids(raw))
    ingested.attrs[SOURCE_HASH_KEY] = source_hash
    return ingested


def _check_raw_file(actual_hash: str, expected_hash: str) -> None:
    """P1: fail unless the raw file's hash is the expected one."""
    if actual_hash != expected_hash:
        raise ValueError(
            f"P1: the raw transactions file's hash is {actual_hash}, expected {expected_hash}"
        )


def _check_output(ingested: pd.DataFrame, expected_rows: int) -> None:
    """P1: fail unless `ingested` meets its contract and has the expected number of rows."""
    IngestedTransactionsContract.validate(ingested, lazy=True, inplace=True)
    if len(ingested) != expected_rows:
        raise ValueError(
            f"P1: ingested transactions: {len(ingested):,}, expected rows: {expected_rows:,}"
        )


def _ingested_path() -> Path:
    """Absolute path of the ingested transactions file."""
    return repo_path(load_config("data")["paths"]["ingested_transactions"])


def load_ingested_transactions(path: Path | None = None) -> pd.DataFrame:
    """Read the ingested transactions and check them against their contract.

    The raw file's hash is in the returned frame's `attrs`, under `SOURCE_HASH_KEY`.

    Raises:
        pandera.errors.SchemaErrors: The file breaks the ingested transactions contract.
        ValueError: The file does not record the raw file's hash.
    """
    ingested = pd.read_parquet(path or _ingested_path())
    IngestedTransactionsContract.validate(ingested, lazy=True, inplace=True)
    if not ingested.attrs.get(SOURCE_HASH_KEY):
        raise ValueError("ingested transactions file does not record the raw file's hash")
    return ingested


def main() -> None:
    """Command-line entry point: check, ingest, publish and summarise the raw transactions.

    The one place errors are handled: a failure in configuration, the checks or publishing is
    logged once and ends the run with exit code 1. The published file is replaced only once
    every step has passed.
    """
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(levelname)s - %(name)s: %(message)s"
    )
    try:
        config = load_config("data")
        raw_path = load.raw_file("transactions")
        expected = config["expected"][config["files"]["transactions"]]
        logger.info("P1: checking the raw file's hash")
        source_hash = sha256(raw_path)
        _check_raw_file(source_hash, expected["sha256"])
        logger.info("P1: ingesting %s", raw_path.name)
        raw = load.load_raw_transactions(raw_path, as_written=True)
        ingested = ingest_transactions(raw, source_hash)
        _check_output(ingested, expected["rows"])
        path = _ingested_path()
        logger.info("Publishing %s", path)
        publish(ingested, path, audit=load_ingested_transactions)
    except Exception:
        logger.exception("ingestion failed")
        raise SystemExit(1) from None

    print(f"transactions ingested: {len(ingested):,}")
    print(f"raw file hash: {source_hash}")
    print(f"published to {path}")


if __name__ == "__main__":
    main()
