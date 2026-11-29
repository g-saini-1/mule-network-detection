"""Tests for ingestion (P1), using small hand-built raw transaction files and tables."""

import pandera.pandas as pa
import pytest
from builders import GOOD_ROW, SOURCE_HASH, raw_text, raw_transactions_file, txn

from mule_detection.source import load
from mule_detection.source.ingest import _check_output, _check_raw_file, ingest_transactions


def ingested(*rows):
    """Ingested transactions from typed rows, the default rows if none are given."""
    return ingest_transactions(raw_text(*rows), SOURCE_HASH)


# --- P1: ingesting --------------------------------------------------------------------------------


def test_p1_transaction_id_comes_first_and_is_each_rows_position():
    result = ingested(txn(from_account="A"), txn(from_account="B"), txn(from_account="C"))
    assert result.columns.tolist() == ["transaction_id", *load.TRANSACTION_COLUMNS]
    assert result["transaction_id"].tolist() == [0, 1, 2]


def test_p1_fields_are_kept_as_written_in_the_raw_file(tmp_path):
    raw = load.load_raw_transactions(raw_transactions_file(tmp_path, GOOD_ROW), as_written=True)
    result = ingest_transactions(raw, SOURCE_HASH)
    assert result.loc[0, load.TRANSACTION_COLUMNS].tolist() == GOOD_ROW  # e.g. bank "010" kept


def test_p1_the_raw_files_hash_is_recorded():
    assert ingested().attrs[load.SOURCE_HASH_KEY] == SOURCE_HASH


def test_p1_the_raw_table_is_left_unchanged():
    raw = raw_text()
    ingest_transactions(raw, SOURCE_HASH)
    assert raw.columns.tolist() == load.TRANSACTION_COLUMNS
    assert raw.attrs == {}


# --- P1: checks -----------------------------------------------------------------------------------


def test_p1_a_raw_file_with_the_expected_hash_passes():
    _check_raw_file(SOURCE_HASH, SOURCE_HASH)


def test_p1_a_raw_file_with_another_hash_fails():
    with pytest.raises(ValueError, match=r"hash is b{64}, expected a{64}"):
        _check_raw_file("b" * 64, SOURCE_HASH)


def test_p1_ingested_transactions_with_the_expected_rows_pass():
    _check_output(ingested(), expected_rows=2)


def test_p1_ingested_transactions_without_the_expected_rows_fail():
    with pytest.raises(ValueError, match="ingested transactions: 2, expected rows: 3"):
        _check_output(ingested(), expected_rows=3)


def test_p1_ingested_transactions_that_break_their_contract_fail():
    with pytest.raises(pa.errors.SchemaErrors, match="from_account"):
        _check_output(ingested(txn(from_account="")), expected_rows=1)
