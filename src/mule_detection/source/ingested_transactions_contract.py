"""Data contract for ingested transactions, the output of ingestion (P1).

Produced by `ingest_transactions` and consumed by transaction preparation and ground truth.
Contracts are described in DEVELOPMENT.md ("Data"); tests are in
`tests/source/test_ingested_transactions_contract.py`.
"""

import numpy as np
import pandera.pandas as pa
from pandera.typing import DataFrame, Series

__all__ = ["IngestedTransactionsContract"]


class IngestedTransactionsContract(pa.DataFrameModel):
    """`transaction_id`, then every raw field as non-empty text, in file order (P1)."""

    transaction_id: Series[int] = pa.Field(ge=0, unique=True)
    timestamp: Series[str] = pa.Field(str_length={"min_value": 1})
    from_bank: Series[str] = pa.Field(str_length={"min_value": 1})
    from_account: Series[str] = pa.Field(str_length={"min_value": 1})
    to_bank: Series[str] = pa.Field(str_length={"min_value": 1})
    to_account: Series[str] = pa.Field(str_length={"min_value": 1})
    amount_received: Series[str] = pa.Field(str_length={"min_value": 1})
    receiving_currency: Series[str] = pa.Field(str_length={"min_value": 1})
    amount_paid: Series[str] = pa.Field(str_length={"min_value": 1})
    payment_currency: Series[str] = pa.Field(str_length={"min_value": 1})
    payment_format: Series[str] = pa.Field(str_length={"min_value": 1})
    is_laundering: Series[str] = pa.Field(str_length={"min_value": 1})

    class Config:
        """Reject missing and extra columns, and columns out of order."""

        strict = True
        ordered = True

    @pa.dataframe_check(error="transaction_id is not each row's position (P1)")
    @classmethod
    def ids_are_row_positions(cls, ingested: DataFrame["IngestedTransactionsContract"]) -> bool:
        """P1: the nth row has `transaction_id` n."""
        return bool(np.array_equal(ingested["transaction_id"].to_numpy(), np.arange(len(ingested))))
