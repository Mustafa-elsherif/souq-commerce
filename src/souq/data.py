"""The pinned source file, checked before any use.

Online Retail II (Chen, 2019; UCI Machine Learning Repository, dataset 502; CC BY 4.0):
every line of every invoice of a UK online gift shop, many of whose customers are
wholesalers, from 1 December 2009 to 9 December 2011. The UCI site is not used here. The
same data is taken from an R package's data file on GitHub at a fixed commit, converted
once to Parquet, and can be compared with the first edition of the dataset from another
copy.
"""

from __future__ import annotations

import hashlib
import io
import urllib.request
import warnings
import zipfile
from pathlib import Path

import duckdb
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

SOURCE = (
    "https://raw.githubusercontent.com/allanvc/onlineretail2/"
    "35b2729b7bb4c46831cb4fb4efde29edd3a8dd7e/data/onlineretail2.rda"
)
SHA256 = "be2480b1fcb1fa123f90d731f63ab3cf44f6c97cba0a38eabee93759d411c6f7"
FIRST_EDITION = (
    "https://raw.githubusercontent.com/aakashsyadav1999/online-retail-dataset/"
    "f6c14b59dae642e651468385cbc66314e9573b07/online%2Bretail.zip"
)
FIRST_SHA256 = "f5385cbb54bbebf7196389109c6b0621faab0c304e3702548165e71c84aede8b"
ROWS = 1_067_371  # UCI's count of instances
FIRST_SHEET = 525_461  # lines in the workbook's "Year 2009-2010" sheet
LIMIT = 64_000_000


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def download(url: str, expected: str) -> bytes:
    if not url.startswith("https://raw.githubusercontent.com/"):
        raise ValueError("only the pinned GitHub copies are fetched")
    with urllib.request.urlopen(url, timeout=120) as reply:  # noqa: S310 - fixed https URL
        raw = reply.read(LIMIT + 1)
    if len(raw) > LIMIT or digest(raw) != expected:
        raise ValueError(f"{url.rsplit('/', 1)[-1]} does not match the pinned hash")
    return raw


def text(column) -> pa.Array:
    """A text column as Arrow strings, with missing values kept missing."""
    return pa.Array.from_pandas(column).cast(pa.string())


def convert(raw: bytes) -> pa.Table:
    """The R data frame as an Arrow table, with each line's position in the file kept."""
    import rdata

    with warnings.catch_warnings():  # rdata warns that it has no class for R dates
        warnings.simplefilter("ignore")
        frame = rdata.conversion.convert(rdata.parser.parse_data(raw))["onlineretail2"]
    seconds = frame["InvoiceDate"].to_numpy(dtype=float)
    customer = frame["CustomerID"].to_numpy(dtype=float)
    return pa.table(
        {
            "line": np.arange(len(frame), dtype=np.int64),
            "invoice": text(frame["Invoice"]),
            "stock_code": text(frame["StockCode"]),
            "description": text(frame["Description"]),
            "quantity": frame["Quantity"].to_numpy(dtype=float).astype(np.int64),
            "time": pa.array((seconds * 1e6).astype("int64"), pa.timestamp("us")),
            "price": frame["Price"].to_numpy(dtype=float),
            "customer": pa.array(
                np.where(np.isnan(customer), 0, customer).astype(np.int64), mask=np.isnan(customer)
            ),
            "country": text(frame["Country"]),
        }
    )


def fetch(folder: Path) -> Path:
    """Download and convert once, into `folder`. The Parquet file records its source."""
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / "lines.parquet"
    if out.exists() and pq.read_metadata(out).metadata.get(b"source_sha256") == SHA256.encode():
        return folder
    table = convert(download(SOURCE, SHA256))
    if table.num_rows != ROWS:
        raise ValueError(f"expected {ROWS} lines, found {table.num_rows}")
    table = table.replace_schema_metadata({"source_sha256": SHA256})
    partial = out.with_suffix(".part")
    pq.write_table(table, partial)
    partial.replace(out)
    return folder


def connect(folder: Path) -> duckdb.DuckDBPyConnection:
    """An in-memory database holding the lines, with no access to anything else."""
    path = folder / "lines.parquet"
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing; run `souq fetch` first")
    if pq.read_metadata(path).metadata.get(b"source_sha256") != SHA256.encode():
        raise ValueError(f"{path} was not made from the pinned source")
    db = duckdb.connect()
    # One thread: sums of money then always add up in the same order, so every run gives
    # the same features to the last digit, and the same trees.
    db.execute("SET threads = 1")
    db.execute("CREATE TABLE raw AS SELECT * FROM read_parquet(?)", [str(path)])
    db.execute("SET enable_external_access = false")
    db.execute("SET lock_configuration = true")
    if db.execute("SELECT count(*) FROM raw").fetchone()[0] != ROWS:
        raise ValueError("the Parquet file does not hold every line")
    return db


def first_edition() -> list[tuple]:
    """Lines of the dataset's first edition (December 2010 to December 2011), as
    (invoice, stock code, quantity, minute). Needs the optional openpyxl."""
    import openpyxl

    with zipfile.ZipFile(io.BytesIO(download(FIRST_EDITION, FIRST_SHA256))) as z:
        book = openpyxl.load_workbook(io.BytesIO(z.read("Online Retail.xlsx")), read_only=True)
    rows = book.active.iter_rows(values_only=True)
    next(rows)
    return [(str(r[0]), str(r[1]), int(r[3]), r[4].strftime("%Y-%m-%d %H:%M")) for r in rows]
