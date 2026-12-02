"""Tests for the transaction labels contract, using small hand-built label tables."""

import pytest
from builders import transaction_labels
from contract_checks import broken_rules

from mule_detection.evaluation.transaction_labels_contract import (
    TransactionLabelsContract as Labels,
)

TAGS_TOGETHER = "scheme_id and laundering_pattern must be both filled or both empty"


def test_t3_valid_labels_meet_the_contract():
    assert broken_rules(Labels, transaction_labels((0, None, None), (1, 1, "FAN-IN"))) == set()


@pytest.mark.parametrize(
    ("labels", "expected"),
    [
        pytest.param(
            transaction_labels((1, 1, "FAN-IN")).drop(columns="is_laundering"),
            {("is_laundering", "column_in_dataframe")},
            id="missing column",
        ),
        pytest.param(
            transaction_labels((1, 1, "FAN-IN")).assign(timestamp=0),
            {("timestamp", "column_in_schema")},
            id="extra column",
        ),
        pytest.param(
            transaction_labels((1, 1, "FAN-IN")).astype({"is_laundering": "int64"}),
            {("is_laundering", "dtype")},
            id="wrong type",
        ),
        pytest.param(
            transaction_labels((2, None, None)),
            {("is_laundering", "isin")},
            id="flag other than 0 or 1",
        ),
        pytest.param(
            transaction_labels((1, 0, "FAN-IN")),
            {("scheme_id", "greater_than_or_equal_to")},
            id="scheme ID below 1",
        ),
        pytest.param(
            transaction_labels((1, 1, "Fan-in")),
            {("laundering_pattern", "str_matches")},
            id="pattern not written as in the file",
        ),
        pytest.param(
            transaction_labels((1, 1, None)),
            {("TransactionLabelsContract", TAGS_TOGETHER)},
            id="scheme ID without a pattern",
        ),
        pytest.param(
            transaction_labels((1, None, "FAN-IN")),
            {("TransactionLabelsContract", TAGS_TOGETHER)},
            id="pattern without a scheme ID",
        ),
        pytest.param(
            transaction_labels((0, None, None), (0, None, None)).assign(transaction_id=[0, 0]),
            {("transaction_id", "field_uniqueness")},
            id="repeated transaction ID",
        ),
    ],
)
def test_t3_labels_that_break_the_contract_are_rejected(labels, expected):
    assert broken_rules(Labels, labels) == expected
