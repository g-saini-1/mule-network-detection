"""Load the raw HI-Small files and the ingested transactions into pandas.

The transactions file has two columns both named `Account` (sender, then receiver), so
columns are named by position rather than by header. Bank codes are zero-padded
inconsistently in the transactions file (e.g. `010` and `0010` are both bank 10), while the
accounts file stores them unpadded; `normalise_bank_id` maps both to the unpadded form.

`load_transactions` types the ingested transactions, which already carry their
`transaction_id` (P1), as set in P2 of `docs/data/transaction_preparation_guide.md`.
"""

import re
from pathlib import Path

import pandas as pd

from mule_detection.source.ingested_transactions_contract import IngestedTransactionsContract
from mule_detection.utils.config import load_config, repo_path

__all__ = [
    "ACCOUNT_COLUMNS",
    "ACCOUNT_HEADER",
    "PATTERN_ROW_COLUMNS",
    "SOURCE_HASH_KEY",
    "TIMESTAMP_FORMAT",
    "TRANSACTION_COLUMNS",
    "TRANSACTION_HEADER",
    "UNPADDED_BANK_ID",
    "ingested_path",
    "load_accounts",
    "load_ingested_transactions",
    "load_pattern_lines",
    "load_pattern_rows",
    "load_raw_accounts",
    "load_raw_transactions",
    "load_transactions",
    "normalise_bank_id",
    "raw_file",
    "read_header",
]

TRANSACTION_HEADER = [
    "Timestamp",
    "From Bank",
    "Account",
    "To Bank",
    "Account",
    "Amount Received",
    "Receiving Currency",
    "Amount Paid",
    "Payment Currency",
    "Payment Format",
    "Is Laundering",
]
TRANSACTION_COLUMNS = [
    "timestamp",
    "from_bank",
    "from_account",
    "to_bank",
    "to_account",
    "amount_received",
    "receiving_currency",
    "amount_paid",
    "payment_currency",
    "payment_format",
    "is_laundering",
]
ACCOUNT_HEADER = ["Bank Name", "Bank ID", "Account Number", "Entity ID", "Entity Name"]
ACCOUNT_COLUMNS = ["bank_name", "bank_id", "account_number", "entity_id", "entity_name"]

TIMESTAMP_FORMAT = "%Y/%m/%d %H:%M"
# A bank ID as `normalise_bank_id` returns it: digits without zero-padding, or "0" (P2).
UNPADDED_BANK_ID = r"^(0|[1-9][0-9]*)\Z"
# The file-metadata key under which the ingested transactions record the raw file's hash.
SOURCE_HASH_KEY = "source_sha256"


def raw_file(key: str) -> Path:
    """Absolute path of a configured raw file, e.g. `raw_file("transactions")`."""
    config = load_config("data")
    file_name: str = config["files"][key]
    return repo_path(config["paths"]["raw"]) / file_name


def read_header(path: Path) -> list[str]:
    """Return a CSV file's header row exactly as written, duplicates included."""
    with path.open() as fh:
        return fh.readline().rstrip("\r\n").split(",")


def normalise_bank_id(banks: pd.Series) -> pd.Series:
    """Strip zero-padding from bank codes, keeping them as strings (`"0010"` -> `"10"`)."""
    return banks.str.lstrip("0").replace("", "0")


def load_raw_transactions(
    path: Path | None = None, *, columns: list[str] | None = None, as_written: bool = False
) -> pd.DataFrame:
    """Transactions with every column as an unparsed string, named by position.

    `columns` reads only those columns, by their names in `TRANSACTION_COLUMNS`; all by default.
    They come back in file order, whatever order they are given in, and a name not in
    `TRANSACTION_COLUMNS` raises a `ValueError`. By default, an empty field or text such as `NA`
    is read as a missing value; with `as_written`, every field comes back exactly as written,
    e.g. `"NA"` or `""` (P1).
    """
    path = path or raw_file("transactions")
    return pd.read_csv(
        path,
        header=0,
        names=TRANSACTION_COLUMNS,
        dtype=str,
        usecols=columns,
        na_filter=not as_written,
    )


def load_raw_accounts(path: Path | None = None) -> pd.DataFrame:
    """Accounts with every column as an unparsed string."""
    path = path or raw_file("accounts")
    return pd.read_csv(path, header=0, names=ACCOUNT_COLUMNS, dtype=str)


def ingested_path() -> Path:
    """Absolute path of the ingested transactions file."""
    return repo_path(load_config("data")["paths"]["ingested_transactions"])


def load_ingested_transactions(path: Path | None = None) -> pd.DataFrame:
    """Read the ingested transactions and check them against their contract.

    The raw file's hash is in the returned frame's `attrs`, under `SOURCE_HASH_KEY`.

    Raises:
        pandera.errors.SchemaErrors: The file breaks the ingested transactions contract.
        ValueError: The file does not record the raw file's hash.
    """
    ingested = pd.read_parquet(path or ingested_path())
    IngestedTransactionsContract.validate(ingested, lazy=True, inplace=True)
    if not ingested.attrs.get(SOURCE_HASH_KEY):
        raise ValueError("ingested transactions file does not record the raw file's hash")
    return ingested


def load_transactions(path: Path | None = None) -> pd.DataFrame:
    """P2: the ingested transactions with typed columns.

    `transaction_id` stays the first column, as ingestion assigned it (P1). Timestamps are
    parsed, amounts are floats, the laundering flag is 0 or 1, bank IDs are unpadded, and
    currencies and payment formats are categories. `path` is an ingested transactions file.
    """
    df = load_ingested_transactions(path)
    df["timestamp"] = pd.to_datetime(df["timestamp"], format=TIMESTAMP_FORMAT)
    for col in ["amount_received", "amount_paid"]:
        df[col] = df[col].astype(float)
    df["is_laundering"] = df["is_laundering"].astype("int8")
    for col in ["from_bank", "to_bank"]:
        df[col] = normalise_bank_id(df[col])
    for col in ["receiving_currency", "payment_currency", "payment_format"]:
        df[col] = df[col].astype("category")
    return df


def load_accounts(path: Path | None = None) -> pd.DataFrame:
    """Typed accounts with unpadded bank IDs."""
    df = load_raw_accounts(path)
    df["bank_id"] = normalise_bank_id(df["bank_id"])
    return df


def load_pattern_lines(path: Path | None = None) -> list[str]:
    """Lines of the laundering patterns file, without line endings."""
    path = path or raw_file("patterns")
    return Path(path).read_text().splitlines()


# The line that opens a block in the patterns file; the group is the name after "- ", up to the
# first ":" if the line has one (T2).
_PATTERN_BEGIN = re.compile(r"^BEGIN LAUNDERING ATTEMPT - ([^:]+)")
_PATTERN_END = "END LAUNDERING ATTEMPT"
PATTERN_ROW_COLUMNS = ["line_number", "block", "laundering_pattern", *TRANSACTION_COLUMNS]


def load_pattern_rows(path: Path | None = None) -> pd.DataFrame:
    """One row per transaction line of the patterns file, with the block it sits in (T2).

    `block` is the block's position in the file, from 1, and `laundering_pattern` is the name after
    `BEGIN LAUNDERING ATTEMPT - ` on the block's first line, up to the first `:` if the line has
    one, as written. The transaction's fields are kept as written, named by position as in
    `TRANSACTION_COLUMNS`. `line_number` is the line in the file, from 1. Blank lines are
    skipped.

    Raises:
        ValueError: A transaction line sits outside a block, or has the wrong number of fields.
    """
    rows = []
    block, pattern = 0, None
    for number, line in enumerate(load_pattern_lines(path), start=1):
        begin = _PATTERN_BEGIN.match(line)
        if begin:
            block, pattern = block + 1, begin.group(1)
        elif line.startswith(_PATTERN_END):
            pattern = None
        elif line.strip():
            fields = line.split(",")
            if pattern is None:
                raise ValueError(f"patterns file line {number} is a transaction outside a block")
            if len(fields) != len(TRANSACTION_COLUMNS):
                raise ValueError(
                    f"patterns file line {number} has {len(fields)} fields, "
                    f"expected {len(TRANSACTION_COLUMNS)}"
                )
            rows.append([number, block, pattern, *fields])
    return pd.DataFrame(rows, columns=PATTERN_ROW_COLUMNS).astype(
        {"line_number": "int64", "block": "int64"}
    )
