"""Write, audit, publish: save a dataset file so a failed run leaves the previous one as it was.

The approach is set out in DEVELOPMENT.md ("Data"); tests are in `tests/utils/test_publish.py`.
"""

from collections.abc import Callable
from pathlib import Path

import pandas as pd

__all__ = ["publish"]


def publish(frame: pd.DataFrame, path: Path, *, audit: Callable[[Path], object]) -> None:
    """Write `frame` as Parquet to `path` by write, audit, publish.

    `frame` is written to a temporary Parquet file beside `path`, `audit` reads that file and
    raises if it is not fit to publish, and only then is the file renamed onto `path`. The
    temporary file sits beside `path`, so the rename is atomic. If any step fails, the temporary
    file is removed and the file at `path`, if there is one, is left as it was.

    Args:
        frame: The dataset to save, written without its index.
        path: Where the dataset is published.
        audit: Reads a written file as the dataset's consumers do, e.g. its loader with its
            contract check. A change in the Parquet round trip, such as a column's type, is then
            caught before the file is published. Its return value is ignored.

    Raises:
        Exception: Whatever the Parquet write or `audit` raises; the file at `path` is then
            unchanged.
    """
    temporary = path.with_name(path.name + ".tmp")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        frame.to_parquet(temporary, index=False)
        audit(temporary)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
