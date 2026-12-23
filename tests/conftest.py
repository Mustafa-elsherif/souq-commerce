from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def db():
    from souq import data

    if not (ROOT / "data" / "lines.parquet").exists():
        pytest.skip("the source file has not been downloaded")
    return data.connect(ROOT / "data")
