"""Tests for the ingested transactions contract, using small hand-built tables."""

import pytest
from builders import raw_text, txn
from contract_checks import broken_rules

from mule_detection.source.ingested_transactions_contract import (
    IngestedTransactionsContract as Ingested,
)

POSITIONS = "transaction_id is not each row's position (P1)"


def ingested(*rows):
    """Ingested transactions built by hand: raw text rows with IDs from 0."""
    table = raw_text(*rows)
    table.insert(0, "transaction_id", range(len(table)))
    return table


def test_p1_valid_ingested_transactions_meet_the_contract():
    assert broken_rules(Ingested, ingested()) == set()


@pytest.mark.parametrize(
    ("table", "expected"),
    [
        pytest.param(
            ingested().drop(columns="payment_format"),
            {("payment_format", "column_in_dataframe")},
            id="missing column",
        ),
        pytest.param(
            ingested().assign(scheme_id="1"),
            {("scheme_id", "column_in_schema")},
            id="extra column",
        ),
        pytest.param(
            ingested().astype({"transaction_id": float}),
            {("transaction_id", "dtype")},
            id="wrong type",
        ),
        pytest.param(
            ingested(txn(), txn(to_account="")),
            {("to_account", "str_length")},
            id="empty field",
        ),
        pytest.param(
            ingested(txn(), txn(to_account=None)),
            {("to_account", "not_nullable")},
            id="missing field",
        ),
        pytest.param(
            ingested().assign(transaction_id=[0, 2]),
            {("IngestedTransactionsContract", POSITIONS)},
            id="ID that is not the row position",
        ),
    ],
)
def test_p1_ingested_transactions_that_break_the_contract_are_rejected(table, expected):
    assert broken_rules(Ingested, table) == expected
