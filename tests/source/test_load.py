"""Tests for the raw-data loaders, using small hand-built files."""

import pandas as pd
import pandera.pandas as pa
import pytest
from builders import GOOD_ROW, SOURCE_HASH, ingested_transactions_file, raw_transactions_file

from mule_detection.source import load

# --- raw loaders ----------------------------------------------------------------------------------


def test_load_raw_transactions_names_duplicate_account_columns_by_position(tmp_path):
    path = raw_transactions_file(tmp_path, GOOD_ROW)
    df = load.load_raw_transactions(path)
    assert df.columns.tolist() == load.TRANSACTION_COLUMNS
    assert df.loc[0, "from_account"] == "8000EBD30"
    assert df.loc[0, "to_account"] == "8000F5340"
    assert df.loc[0, "from_bank"] == "010"  # leading zero kept as text
    assert load.read_header(path) == load.TRANSACTION_HEADER


def test_load_raw_transactions_reads_only_the_columns_asked_for_in_file_order(tmp_path):
    received_differs = [*GOOD_ROW[:5], "50.00", "Euro", *GOOD_ROW[7:]]
    path = raw_transactions_file(tmp_path, received_differs)
    df = load.load_raw_transactions(path, columns=["payment_currency", "amount_paid"])
    assert df.columns.tolist() == ["amount_paid", "payment_currency"]
    assert df.to_dict("records") == [{"amount_paid": "3697.34", "payment_currency": "US Dollar"}]


@pytest.mark.parametrize("written", ["NA", "null", ""])
def test_p1_load_raw_transactions_as_written_keeps_text_that_looks_missing(tmp_path, written):
    path = raw_transactions_file(tmp_path, [*GOOD_ROW[:2], written, *GOOD_ROW[3:]])
    df = load.load_raw_transactions(path, as_written=True)
    assert df.loc[0, "from_account"] == written


def test_load_raw_transactions_by_default_reads_text_that_looks_missing_as_missing(tmp_path):
    path = raw_transactions_file(tmp_path, [*GOOD_ROW[:2], "NA", *GOOD_ROW[3:]])
    assert pd.isna(load.load_raw_transactions(path).loc[0, "from_account"])


# --- reading the ingested transactions ------------------------------------------------------------


def test_ingested_transactions_read_back_unchanged_with_the_raw_files_hash(tmp_path):
    result = load.load_ingested_transactions(ingested_transactions_file(tmp_path, GOOD_ROW))
    expected = pd.DataFrame([[0, *GOOD_ROW]], columns=["transaction_id", *load.TRANSACTION_COLUMNS])
    pd.testing.assert_frame_equal(result, expected, check_dtype=False)
    assert result["transaction_id"].dtype == "int64"
    assert result.attrs[load.SOURCE_HASH_KEY] == SOURCE_HASH


def test_reading_ingested_transactions_without_the_raw_files_hash_fails(tmp_path):
    path = ingested_transactions_file(tmp_path, GOOD_ROW)
    unrecorded = pd.read_parquet(path)
    unrecorded.attrs = {}
    unrecorded.to_parquet(path, index=False)
    with pytest.raises(ValueError, match="does not record the raw file's hash"):
        load.load_ingested_transactions(path)


def test_reading_ingested_transactions_that_break_the_contract_fails(tmp_path):
    path = ingested_transactions_file(tmp_path, GOOD_ROW)
    pd.read_parquet(path).drop(columns="payment_format").to_parquet(path, index=False)
    with pytest.raises(pa.errors.SchemaErrors, match="payment_format"):
        load.load_ingested_transactions(path)


# --- P2 -------------------------------------------------------------------------------------------


def test_p2_bank_ids_lose_padding_but_keep_zero():
    banks = pd.Series(["010", "0010", "10", "03208", "0", "000"])
    assert load.normalise_bank_id(banks).tolist() == ["10", "10", "10", "3208", "0", "0"]


def test_p2_the_ingested_transaction_id_is_kept_first(tmp_path):
    second = [*GOOD_ROW[:2], "8000ABC00", *GOOD_ROW[3:]]
    df = load.load_transactions(ingested_transactions_file(tmp_path, GOOD_ROW, second))
    assert df.columns.tolist() == ["transaction_id", *load.TRANSACTION_COLUMNS]
    assert df["transaction_id"].tolist() == [0, 1]
    assert df["from_account"].tolist() == ["8000EBD30", "8000ABC00"]


def test_p2_columns_are_parsed_to_their_types(tmp_path):
    df = load.load_transactions(ingested_transactions_file(tmp_path, GOOD_ROW))
    assert df.loc[0, "timestamp"] == pd.Timestamp("2022-09-01 00:20")
    assert df.loc[0, "amount_paid"] == pytest.approx(3697.34)
    assert df.loc[0, "is_laundering"] == 0
    assert (df.loc[0, "from_bank"], df.loc[0, "to_bank"]) == ("10", "10")


# --- patterns file (T2) ---------------------------------------------------------------------------

PATTERN_ROW = ",".join([*GOOD_ROW[:-1], "1"])
OTHER_ROW = ",".join([*GOOD_ROW[:2], "8000ABC00", *GOOD_ROW[3:-1], "1"])


def patterns_file(tmp_path, *lines):
    """A patterns file in `tmp_path` holding the lines given."""
    path = tmp_path / "patterns.txt"
    path.write_text("\n".join(lines) + "\n")
    return path


def test_t2_pattern_rows_take_their_blocks_position_and_name_with_or_without_a_colon(tmp_path):
    path = patterns_file(
        tmp_path,
        "BEGIN LAUNDERING ATTEMPT - FAN-OUT:  Max 16-degree Fan-Out",
        PATTERN_ROW,
        "END LAUNDERING ATTEMPT - FAN-OUT",
        "",
        "BEGIN LAUNDERING ATTEMPT - STACK",
        OTHER_ROW,
        "END LAUNDERING ATTEMPT - STACK",
    )
    rows = load.load_pattern_rows(path)
    assert rows[["line_number", "block", "laundering_pattern"]].to_dict("records") == [
        {"line_number": 2, "block": 1, "laundering_pattern": "FAN-OUT"},
        {"line_number": 6, "block": 2, "laundering_pattern": "STACK"},
    ]


def test_t2_pattern_rows_keep_their_fields_as_written_named_by_position(tmp_path):
    path = patterns_file(
        tmp_path, "BEGIN LAUNDERING ATTEMPT - STACK: x", PATTERN_ROW, "END LAUNDERING ATTEMPT"
    )
    rows = load.load_pattern_rows(path)
    assert rows.columns.tolist() == load.PATTERN_ROW_COLUMNS
    assert rows.loc[0, load.TRANSACTION_COLUMNS].tolist() == PATTERN_ROW.split(",")


@pytest.mark.parametrize(
    "lines",
    [
        pytest.param([PATTERN_ROW], id="before any block"),
        pytest.param(
            ["BEGIN LAUNDERING ATTEMPT - STACK: x", "END LAUNDERING ATTEMPT", PATTERN_ROW],
            id="after a block ends",
        ),
    ],
)
def test_t2_a_transaction_line_outside_a_block_fails(tmp_path, lines):
    with pytest.raises(ValueError, match=f"line {len(lines)} is a transaction outside a block"):
        load.load_pattern_rows(patterns_file(tmp_path, *lines))


def test_t2_a_transaction_line_with_the_wrong_number_of_fields_fails(tmp_path):
    path = patterns_file(tmp_path, "BEGIN LAUNDERING ATTEMPT - STACK: x", "a,b,c")
    with pytest.raises(ValueError, match="line 2 has 3 fields, expected 11"):
        load.load_pattern_rows(path)
