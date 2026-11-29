"""Tests for the transaction labels T1 to T3, using small hand-built ingested transactions."""

import re

import pandas as pd
import pandera.pandas as pa
import pytest
from builders import SOURCE_HASH, raw_text, transaction_labels, txn

from mule_detection.evaluation.transaction_labels import (
    _check_output,
    _count_pattern_rows,
    build_transaction_labels,
    load_transaction_labels,
)
from mule_detection.source import load
from mule_detection.source.ingest import ingest_transactions

A, B, C = txn(from_account="A"), txn(from_account="B"), txn(from_account="C")


def laundering(row):
    """`row` with its laundering flag set to 1."""
    return {**row, "is_laundering": 1}


def ingested(*rows):
    """Ingested transactions from typed rows, with IDs from 0 and `SOURCE_HASH` recorded."""
    return ingest_transactions(raw_text(*rows), SOURCE_HASH)


def pattern_rows(*entries):
    """Pattern rows from (block, laundering_pattern, row) entries, on patterns-file lines 2, 3..."""
    if not entries:
        return pd.DataFrame(columns=load.PATTERN_ROW_COLUMNS)
    blocks, names, rows = zip(*entries, strict=True)
    table = raw_text(*rows).reset_index(drop=True)
    table.insert(0, "laundering_pattern", list(names))
    table.insert(0, "block", pd.Series(blocks, dtype="int64"))
    table.insert(0, "line_number", pd.Series(range(2, 2 + len(entries)), dtype="int64"))
    return table


# --- T1 -------------------------------------------------------------------------------------------


def test_t1_is_laundering_is_each_ingested_transactions_flag():
    labels = build_transaction_labels(ingested(A, laundering(B)), pattern_rows())
    assert labels["is_laundering"].tolist() == [0, 1]


def test_t1_labels_keep_the_ingested_transaction_ids():
    labels = build_transaction_labels(ingested(A, B, C), pattern_rows())
    assert labels["transaction_id"].tolist() == [0, 1, 2]


# --- T2 -------------------------------------------------------------------------------------------


def test_t2_pattern_rows_tag_their_transactions_with_their_blocks_position_and_pattern():
    # The blocks are in the opposite order to their transactions, so only the block's position,
    # not a transaction ID or line number, gives these scheme IDs.
    rows = pattern_rows((1, "STACK", laundering(C)), (2, "FAN-IN", laundering(B)))
    labels = build_transaction_labels(ingested(A, laundering(B), laundering(C)), rows)
    expected = transaction_labels((0, None, None), (1, 2, "FAN-IN"), (1, 1, "STACK"))
    pd.testing.assert_frame_equal(labels, expected)


def test_t2_transactions_in_no_block_have_both_tags_empty_whatever_their_flag():
    labels = build_transaction_labels(
        ingested(A, laundering(B), laundering(C)), pattern_rows((1, "STACK", laundering(C)))
    )
    assert labels["scheme_id"].isna().tolist() == [True, True, False]
    assert labels["laundering_pattern"].isna().tolist() == [True, True, False]


def test_t2_rows_are_matched_on_every_field_except_the_flag():
    # The pattern row's flag differs from the transaction's, and it still matches.
    labels = build_transaction_labels(ingested(laundering(A)), pattern_rows((1, "CYCLE", A)))
    assert labels["scheme_id"].tolist() == [1]


def test_labels_record_the_raw_files_hash_from_the_ingested_transactions():
    labels = build_transaction_labels(ingested(A), pattern_rows())
    assert labels.attrs[load.SOURCE_HASH_KEY] == SOURCE_HASH


def test_ingested_transactions_without_the_raw_files_hash_fail():
    unrecorded = ingested(A)
    unrecorded.attrs = {}
    with pytest.raises(ValueError, match="do not record the raw file's hash"):
        build_transaction_labels(unrecorded, pattern_rows())


@pytest.mark.parametrize(
    ("transactions", "rows", "message"),
    [
        pytest.param(
            (A,),
            ((1, "FAN-IN", laundering(B)),),
            "matching no ingested transaction: 1, e.g. patterns file line 2",
            id="no match",
        ),
        pytest.param(
            (laundering(A), laundering(A)),
            ((1, "FAN-IN", laundering(A)),),
            "matching more than one ingested transaction: 1, e.g. patterns file line 2",
            id="more than one match",
        ),
        pytest.param(
            (A,),
            ((1, "FAN-IN", laundering(A)),),
            "laundering flag is 0: 1, e.g. patterns file line 2 and transaction 0",
            id="match flagged 0",
        ),
        pytest.param(
            (laundering(A),),
            ((1, "FAN-IN", laundering(A)), (2, "CYCLE", laundering(A))),
            "matched by rows in more than one block: 1, e.g. transaction 0",
            id="one transaction in two blocks",
        ),
    ],
)
def test_t2_a_pattern_row_that_breaks_t2_fails(transactions, rows, message):
    with pytest.raises(ValueError, match=re.escape(message)):
        build_transaction_labels(ingested(*transactions), pattern_rows(*rows))


# --- T3 -------------------------------------------------------------------------------------------


def test_t3_pattern_rows_are_counted_without_markers_or_blank_lines():
    lines = ["BEGIN LAUNDERING ATTEMPT - STACK", "a,b", "c,d", "END LAUNDERING ATTEMPT", ""]
    assert _count_pattern_rows(lines) == 2


def test_t3_labels_built_from_their_inputs_pass():
    transactions = ingested(A, laundering(B))
    labels = build_transaction_labels(transactions, pattern_rows((1, "FAN-IN", laundering(B))))
    _check_output(labels, transactions, pattern_row_count=1)


def test_t3_labels_that_break_their_contract_fail():
    with pytest.raises(pa.errors.SchemaErrors, match="both filled or both empty"):
        _check_output(transaction_labels((1, 1, None)), ingested(laundering(A)), 1)


@pytest.mark.parametrize(
    ("labels", "message"),
    [
        pytest.param(
            transaction_labels((0, None, None)),
            "label rows: 1, ingested transactions: 2",
            id="an ingested transaction with no label",
        ),
        pytest.param(
            transaction_labels((0, None, None), (0, None, None), (0, None, None)),
            "label rows: 3, ingested transactions: 2",
            id="a label with no ingested transaction",
        ),
        pytest.param(
            transaction_labels((0, None, None), (0, None, None)).assign(transaction_id=[0, 2]),
            "label rows: 2, ingested transactions: 2",
            id="an ID outside the ingested transactions",
        ),
    ],
)
def test_t3_labels_without_exactly_one_row_per_ingested_transaction_fail(labels, message):
    with pytest.raises(ValueError, match=re.escape(message)):
        _check_output(labels, ingested(A, B), pattern_row_count=0)


def test_t3_a_flag_different_from_the_ingested_transaction_fails():
    labels = transaction_labels((0, None, None), (0, None, None))
    message = "differs from the ingested transactions: 1, e.g. transaction 1"
    with pytest.raises(ValueError, match=re.escape(message)):
        _check_output(labels, ingested(A, laundering(B)), pattern_row_count=0)


def test_t3_a_row_repeated_within_one_block_fails_the_pattern_row_count():
    transactions = ingested(laundering(A))
    rows = pattern_rows((1, "FAN-IN", laundering(A)), (1, "FAN-IN", laundering(A)))
    labels = build_transaction_labels(transactions, rows)
    message = "transactions with a scheme_id: 1, rows in the patterns file: 2"
    with pytest.raises(ValueError, match=re.escape(message)):
        _check_output(labels, transactions, pattern_row_count=2)


@pytest.mark.data
def test_t1_to_t3_hold_on_hi_small():
    transactions = load.load_ingested_transactions()
    labels = build_transaction_labels(transactions, load.load_pattern_rows())
    _check_output(labels, transactions, _count_pattern_rows(load.load_pattern_lines()))
    tagged = labels["scheme_id"].notna()
    # data/README.md, Patterns: 370 schemes covering 3,209 laundering transactions, and 1,968
    # laundering transactions in no scheme; Table 6 gives the counts by laundering pattern.
    assert labels["scheme_id"].nunique() == 370
    assert int(tagged.sum()) == 3209
    assert int(((labels["is_laundering"] == 1) & ~tagged).sum()) == 1968
    assert labels.loc[tagged, "laundering_pattern"].value_counts().sort_index().to_dict() == {
        "BIPARTITE": 263,
        "CYCLE": 287,
        "FAN-IN": 318,
        "FAN-OUT": 342,
        "GATHER-SCATTER": 716,
        "RANDOM": 191,
        "SCATTER-GATHER": 626,
        "STACK": 466,
    }


# --- reading the labels file ----------------------------------------------------------------------


def labels_file(tmp_path, labels):
    """`labels` written to a Parquet file in `tmp_path`."""
    path = tmp_path / "transaction_labels.parquet"
    labels.to_parquet(path, index=False)
    return path


def test_labels_read_back_unchanged_with_the_raw_files_hash(tmp_path):
    labels = transaction_labels((0, None, None), (1, 1, "FAN-IN"))
    labels.attrs[load.SOURCE_HASH_KEY] = SOURCE_HASH
    result = load_transaction_labels(labels_file(tmp_path, labels))
    pd.testing.assert_frame_equal(result, transaction_labels((0, None, None), (1, 1, "FAN-IN")))
    assert result.attrs[load.SOURCE_HASH_KEY] == SOURCE_HASH


def test_reading_labels_without_the_raw_files_hash_fails(tmp_path):
    path = labels_file(tmp_path, transaction_labels((0, None, None)))
    with pytest.raises(ValueError, match="does not record the raw file's hash"):
        load_transaction_labels(path)


def test_reading_labels_that_break_the_contract_fails(tmp_path):
    labels = transaction_labels((1, 1, None))
    labels.attrs[load.SOURCE_HASH_KEY] = SOURCE_HASH
    with pytest.raises(pa.errors.SchemaErrors, match="both filled or both empty"):
        load_transaction_labels(labels_file(tmp_path, labels))
