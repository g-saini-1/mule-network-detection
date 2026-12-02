"""Data contract for transaction labels, the ground truth for each transaction (T3).

Produced by `build_transaction_labels` (T1, T2) and read by evaluation only; detection never reads
it. The rules are in `docs/data/transaction_labelling_guide.md`. Contracts are described in
DEVELOPMENT.md ("Data"); tests are in `tests/evaluation/test_transaction_labels_contract.py`.
"""

import numpy as np
import pandas as pd
import pandera.pandas as pa
from pandera.typing import DataFrame, Series

__all__ = ["TransactionLabelsContract"]


class TransactionLabelsContract(pa.DataFrameModel):
    """Exactly these columns, in this order; only the scheme tags may be empty (T2, T3)."""

    transaction_id: Series[int] = pa.Field(ge=0, unique=True)
    is_laundering: Series[np.int8] = pa.Field(isin=[0, 1])
    scheme_id: Series[pd.Int64Dtype] = pa.Field(ge=1, nullable=True)
    laundering_pattern: Series[pd.StringDtype] = pa.Field(str_matches=r"^[A-Z-]+\Z", nullable=True)

    class Config:
        """Reject missing and extra columns, and columns out of order."""

        strict = True
        ordered = True

    @pa.dataframe_check(error="scheme_id and laundering_pattern must be both filled or both empty")
    @classmethod
    def scheme_tags_together(cls, labels: DataFrame["TransactionLabelsContract"]) -> bool:
        """T3: every row has both scheme tags or neither."""
        return bool((labels["scheme_id"].isna() == labels["laundering_pattern"].isna()).all())
