"""Tests for write, audit, publish, using a small hand-built table and stand-in audits."""

import pandas as pd
import pytest

from mule_detection.utils.publish import publish

TABLE = pd.DataFrame({"transaction_id": [0, 1], "amount": [10.0, 20.0]})


def read_back(path):
    """An audit that passes: it reads the file as a consumer would."""
    return pd.read_parquet(path)


def failing_audit(path):
    """An audit that rejects every file."""
    raise ValueError("audit failed")


def test_a_published_file_holds_the_table_without_its_index(tmp_path):
    path = tmp_path / "table.parquet"
    publish(TABLE.set_axis([5, 6]), path, audit=read_back)
    pd.testing.assert_frame_equal(pd.read_parquet(path), TABLE)


def test_the_audit_reads_another_file_beside_the_target_before_anything_is_published(tmp_path):
    path = tmp_path / "table.parquet"
    seen = []
    publish(TABLE, path, audit=lambda written: seen.append((written, path.exists())))
    [(written, published_before_audit)] = seen
    assert written.parent == path.parent
    assert written != path
    assert not published_before_audit


def test_a_failed_audit_leaves_the_previous_file_and_no_temporary_file(tmp_path):
    path = tmp_path / "table.parquet"
    publish(TABLE, path, audit=read_back)
    with pytest.raises(ValueError, match="audit failed"):
        publish(TABLE.assign(amount=0.0), path, audit=failing_audit)
    pd.testing.assert_frame_equal(pd.read_parquet(path), TABLE)
    assert [p.name for p in tmp_path.iterdir()] == ["table.parquet"]


def test_a_missing_folder_is_created(tmp_path):
    path = tmp_path / "interim" / "table.parquet"
    publish(TABLE, path, audit=read_back)
    pd.testing.assert_frame_equal(pd.read_parquet(path), TABLE)
