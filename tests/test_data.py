import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from souq import data


def test_only_pinned_hosts_are_fetched():
    with pytest.raises(ValueError, match="pinned"):
        data.download("http://example.com/x.rda", data.SHA256)


def test_a_file_from_another_source_is_refused(tmp_path):
    with pytest.raises(FileNotFoundError, match="souq fetch"):
        data.connect(tmp_path)
    pq.write_table(
        pa.table({"line": [1]}).replace_schema_metadata({"source_sha256": "x"}),
        tmp_path / "lines.parquet",
    )
    with pytest.raises(ValueError, match="pinned source"):
        data.connect(tmp_path)


def test_every_line_is_there(db):
    rows, customers, first, last = db.execute(
        "SELECT count(*), count(DISTINCT customer), min(time), max(time) FROM raw"
    ).fetchone()
    assert rows == data.ROWS and customers == 5_942
    assert str(first) == "2009-12-01 07:45:00" and str(last) == "2011-12-09 12:50:00"


def test_the_database_reads_nothing_else(db):
    with pytest.raises(duckdb.Error):
        db.execute("SELECT * FROM read_csv('/etc/hostname')")
