"""Transaction labels: each transaction's laundering flag and, where known, its scheme.

The rules T1 to T3 are in `docs/data/transaction_labelling_guide.md`; the reasoning is in
`docs/records/decisions.md`. Tests in `tests/evaluation/test_transaction_labels.py` are named by
rule number.

- T1: `is_laundering` is each ingested transaction's laundering flag.
- T2: each patterns-file row is matched to the ingested transaction equal in every field but the
  flag, which takes the row's block as `scheme_id` and its `laundering_pattern`.
- T3: the output is checked before it is written.

The labels record the raw file's hash, taken from the ingested transactions. The rule functions
are pure; files and config are read only in `main()`.
Run with `python -m mule_detection.evaluation.transaction_labels`.
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from mule_detection.evaluation.transaction_labels_contract import TransactionLabelsContract
from mule_detection.source import load
from mule_detection.utils.config import load_config, repo_path
from mule_detection.utils.publish import publish

__all__ = ["build_transaction_labels", "load_transaction_labels", "main"]

logger = logging.getLogger(__name__)

# T2: the fields a pattern row is matched on, every field but the laundering flag.
_MATCHED_COLUMNS = [c for c in load.TRANSACTION_COLUMNS if c != "is_laundering"]


# --- T2: matching ---------------------------------------------------------------------------------


def _match_pattern_rows(ingested: pd.DataFrame, pattern_rows: pd.DataFrame) -> pd.DataFrame:
    """T2: each pattern row with the ingested transactions it matches, one row per match.

    Each match adds the transaction's `transaction_id` and laundering flag; a pattern row with no
    match has an empty `transaction_id`.
    """
    # A transaction can match only if both its accounts appear among the pattern rows, so the
    # ingested transactions are narrowed to those first. The result is the same as joining all of
    # them, every T2 failure is still found, and the join needs far less memory.
    possible = ingested["from_account"].isin(pattern_rows["from_account"]) & ingested[
        "to_account"
    ].isin(pattern_rows["to_account"])
    candidates = ingested.loc[possible, ["transaction_id", *_MATCHED_COLUMNS, "is_laundering"]]
    return pattern_rows[["line_number", "block", "laundering_pattern", *_MATCHED_COLUMNS]].merge(
        candidates, on=_MATCHED_COLUMNS, how="left"
    )


def _check_matches(matches: pd.DataFrame) -> None:
    """T2: fail unless each pattern row matches exactly one ingested transaction, not flagged 0.

    It also fails if a transaction is matched by rows in more than one block.
    """
    unmatched = matches.loc[matches["transaction_id"].isna(), "line_number"]
    if len(unmatched):
        raise ValueError(
            f"T2: pattern rows matching no ingested transaction: {len(unmatched):,}, "
            f"e.g. patterns file line {unmatched.iloc[0]}"
        )
    repeated = matches.loc[matches["line_number"].duplicated(), "line_number"]
    if len(repeated):
        raise ValueError(
            f"T2: pattern rows matching more than one ingested transaction: "
            f"{repeated.nunique():,}, e.g. patterns file line {repeated.iloc[0]}"
        )
    normal = matches[matches["is_laundering"] == "0"]
    if len(normal):
        raise ValueError(
            f"T2: pattern rows matching a transaction whose laundering flag is 0: "
            f"{len(normal):,}, e.g. patterns file line {normal['line_number'].iloc[0]} and "
            f"transaction {int(normal['transaction_id'].iloc[0])}"
        )
    blocks = matches.groupby("transaction_id")["block"].nunique()
    shared = blocks[blocks > 1]
    if len(shared):
        raise ValueError(
            f"T2: transactions matched by rows in more than one block: {len(shared):,}, "
            f"e.g. transaction {int(shared.index[0])}"
        )


# --- T1 and T2: labels ----------------------------------------------------------------------------


def build_transaction_labels(ingested: pd.DataFrame, pattern_rows: pd.DataFrame) -> pd.DataFrame:
    """T1 and T2: one row per ingested transaction, in `transaction_id` order, with its labels.

    `ingested` is the ingested transactions, with the raw file's hash in its `attrs`, and
    `pattern_rows` the rows of the patterns file, as `load.load_pattern_rows` returns them. The
    labels record the same hash.

    Raises:
        ValueError: `ingested` does not record the raw file's hash; or a pattern row matches no
            ingested transaction, more than one, or one whose laundering flag is 0, or a
            transaction is matched by rows in more than one block (T2).
    """
    if not ingested.attrs.get(load.SOURCE_HASH_KEY):
        raise ValueError("ingested transactions do not record the raw file's hash")
    matches = _match_pattern_rows(ingested, pattern_rows)
    _check_matches(matches)
    tags = matches.drop_duplicates("transaction_id").set_index("transaction_id")
    ids = ingested["transaction_id"]
    labels = pd.DataFrame(
        {
            "transaction_id": ids.to_numpy(),
            "is_laundering": ingested["is_laundering"].astype("int8").to_numpy(),
            "scheme_id": ids.map(tags["block"]).astype("Int64").array,
            "laundering_pattern": ids.map(tags["laundering_pattern"]).astype("string").array,
        }
    )
    labels.attrs[load.SOURCE_HASH_KEY] = ingested.attrs[load.SOURCE_HASH_KEY]
    return labels


# --- T3: output checks ----------------------------------------------------------------------------


def _count_pattern_rows(pattern_lines: list[str]) -> int:
    """T3: the transaction lines in the patterns file, counted apart from the patterns reader."""
    markers = ("BEGIN LAUNDERING ATTEMPT", "END LAUNDERING ATTEMPT")
    return sum(1 for line in pattern_lines if line.strip() and not line.startswith(markers))


def _check_output(labels: pd.DataFrame, ingested: pd.DataFrame, pattern_row_count: int) -> None:
    """T3: fail unless `labels` meets its contract and matches its inputs.

    `transaction_id` must run from 0 to one less than the number of ingested transactions, once
    each; each row's `is_laundering` must equal that of its ingested transaction; and the number
    of rows with a `scheme_id` must equal `pattern_row_count`. `ingested` is in `transaction_id`
    order, as its contract requires (P1).
    """
    # `inplace=True` stops pandera copying the whole table to check it. The contract does not
    # convert types, so the check never changes `labels`.
    TransactionLabelsContract.validate(labels, lazy=True, inplace=True)
    by_id = labels[["transaction_id", "is_laundering"]].sort_values("transaction_id")
    ids = by_id["transaction_id"].to_numpy()
    if not np.array_equal(ids, np.arange(len(ingested))):
        raise ValueError(
            f"T3: transaction IDs must run from 0 to {len(ingested) - 1:,}, one per ingested "
            f"transaction; label rows: {len(labels):,}, ingested transactions: {len(ingested):,}"
        )
    differs = by_id["is_laundering"].astype(str).to_numpy() != ingested["is_laundering"].to_numpy()
    if differs.any():
        raise ValueError(
            f"T3: rows whose is_laundering differs from the ingested transactions: "
            f"{int(differs.sum()):,}, e.g. transaction {int(ids[differs][0])}"
        )
    tagged = int(labels["scheme_id"].notna().sum())
    if tagged != pattern_row_count:
        raise ValueError(
            f"T3: transactions with a scheme_id: {tagged:,}, "
            f"rows in the patterns file: {pattern_row_count:,}"
        )


# --- saving and reading ---------------------------------------------------------------------------


def _labels_path() -> Path:
    """Absolute path of the transaction labels file."""
    return repo_path(load_config("data")["paths"]["transaction_labels"])


def load_transaction_labels(path: Path | None = None) -> pd.DataFrame:
    """Read the transaction labels and check them against their contract.

    The raw file's hash is in the returned frame's `attrs`, under `load.SOURCE_HASH_KEY`.

    Raises:
        pandera.errors.SchemaErrors: The file breaks the transaction labels contract.
        ValueError: The file does not record the raw file's hash.
    """
    labels = pd.read_parquet(path or _labels_path())
    TransactionLabelsContract.validate(labels, lazy=True, inplace=True)
    if not labels.attrs.get(load.SOURCE_HASH_KEY):
        raise ValueError("transaction labels file does not record the raw file's hash")
    return labels


def _run_summary(labels: pd.DataFrame) -> str:
    """Counts for the command-line summary."""
    laundering = labels["is_laundering"] == 1
    tagged = labels["scheme_id"].notna()
    by_pattern = labels.loc[tagged, "laundering_pattern"].value_counts().sort_index()
    return "\n".join(
        [
            f"transactions labelled: {len(labels):,}",
            f"T1 laundering payments: {int(laundering.sum()):,}",
            f"T2 schemes: {labels['scheme_id'].nunique():,}",
            f"T2 laundering payments in a scheme: {int(tagged.sum()):,}",
            f"T2 laundering payments in no scheme: {int((laundering & ~tagged).sum()):,}",
            "T2 laundering payments by laundering pattern:",
            by_pattern.to_string(),
        ]
    )


def main() -> None:
    """Command-line entry point: label, check, publish and summarise the transactions.

    The one place errors are handled: a failure in configuration, labelling, the T3 check or
    publishing is logged once and ends the run with exit code 1. The published file is replaced
    only once every step has passed.
    """
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(levelname)s - %(name)s: %(message)s"
    )
    try:
        ingested = load.load_ingested_transactions()
        logger.info("T1 and T2: labelling the transactions")
        labels = build_transaction_labels(ingested, load.load_pattern_rows())
        logger.info("T3: checking the output")
        _check_output(labels, ingested, _count_pattern_rows(load.load_pattern_lines()))
        path = _labels_path()
        logger.info("Publishing %s", path)
        publish(labels, path, audit=load_transaction_labels)
    except Exception:
        logger.exception("transaction labelling failed")
        raise SystemExit(1) from None

    print(_run_summary(labels))
    print(f"published to {path}")


if __name__ == "__main__":
    main()
