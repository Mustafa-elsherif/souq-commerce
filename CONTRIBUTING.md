# Contributing

```bash
pip install -e ".[dev,check]"
souq fetch
pytest                                   # SOUQ_FIRST_EDITION=1 also compares the first edition
ruff check . && ruff format --check .
python tests/browser_smoke.py            # needs Playwright and Chrome
```

Choose between changes on the window from 11 June 2011. The window from 10 September 2011 is the test; the CI repeats the evaluation and fails if a number moves by more than 1%. If a change is tried on the test window first, say so in the results, as the season feature does.

A change to the customer facts must keep the guarantee in `tests/test_customers.py`: nothing on or after the cutoff day may reach a fact. A change to BG/NBD must still match the reference values in `tests/test_bgnbd.py`.
