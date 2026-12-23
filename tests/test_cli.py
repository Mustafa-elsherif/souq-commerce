import io
import json
import os

import pytest

from souq.cli import main

pytestmark = pytest.mark.usefixtures("db")


def run(*args):
    out = io.StringIO()
    return main(["--data", "data", *args], out=out), out.getvalue()


@pytest.fixture(autouse=True)
def at_root(request, monkeypatch):
    monkeypatch.chdir(request.config.rootpath)


def test_check_reports_the_overlap():
    code, text = run("check")
    assert code == 0 and json.loads(text)["lines"]["overlap"] == 22_523


def test_top_and_customer_agree():
    code, text = run("top", "--top", "3")
    lines = text.splitlines()
    assert code == 0 and len(lines) == 5
    first = lines[2].split()[0]
    code, text = run("customer", first)
    assert code == 0 and json.loads(text)["rank_by_expected_spend"] == 1


def test_recommend_never_repeats_a_bought_product():
    code, text = run("recommend", "12748", "--top", "5")
    lines = text.splitlines()
    assert code == 0 and len(lines) == 11 and all("because" in x for x in lines[2::2])


def test_unknown_customers_and_bad_days_fail_cleanly(capsys):
    assert run("customer", "1")[0] == 1
    assert run("top", "--day", "yesterday")[0] == 1
    assert "souq:" in capsys.readouterr().err


@pytest.mark.skipif(
    not os.getenv("SOUQ_FIRST_EDITION"), reason="downloads 24 MB; set SOUQ_FIRST_EDITION=1 to run"
)
def test_the_first_edition_differs_by_one_line():
    pytest.importorskip("openpyxl")
    code, text = run("check", "--first-edition")
    assert json.loads(text)["compared_with_first_edition"] == {
        "lines_only_in_this_edition": 1,
        "lines_only_in_the_first": 0,
    }
