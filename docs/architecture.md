# Architecture

```
onlineretail2.rda ──► data.py ──► lines.parquet ──► locked DuckDB, one thread
 (pinned, SHA-256)   rdata parser   (records the hash)        │
                                                         clean.py: overlap, copies,
                                                         returns, services, stock moves
                                        ┌──────────────────────┼──────────────────────┐
                                        ▼                      ▼                      ▼
                                 customers.py            recommend.py            weekly sales
                              19 facts per customer      who bought what,        for the page
                              on a cutoff day, and       products first bought
                              the next 90 days           in the window
                                 │        │                    │
                         bgnbd.py      model.py          popularity, cosine,
                      BG/NBD and       trees, naive       implicit ALS
                      Gamma-Gamma      rule                     │
                                 └────────┴───────┬────────────┘
                                                  ▼
                                    scripts/evaluate.py → results.json
                                    scripts/export.py → docs/ (the glass page)
                                    cli.py: top, customer, recommend, check
```

| Module | Job |
|---|---|
| `data.py` | Downloads the pinned R data file, refuses it unless the hash matches, converts it once to Parquet, and opens a DuckDB that can read nothing else |
| `clean.py` | One SQL query that labels every line: sale, return, service, stock move, exact copy, or one of the 22,523 lines counted twice |
| `customers.py` | Facts about every customer as of a cutoff day, from purchases before it, and what they bought in the next 90 days |
| `bgnbd.py` | BG/NBD and Gamma-Gamma written out from the papers and fitted by maximum likelihood with SciPy; checked against the `lifetimes` package |
| `model.py` | Gradient-boosted trees for buying again (classification) and spend (Poisson regression), the probability models, and a naive rule |
| `recommend.py` | Popularity, item-to-item cosine and implicit ALS solved exactly per customer and product |
| `metrics.py` | AUC with intervals, calibration error, totals, and the top tenth's share |
| `cli.py` | `fetch`, `check`, `top`, `customer`, `recommend`, as of any day |

## Choices

- **Write the classic models out.** BG/NBD and Gamma-Gamma are short. Writing them from the papers, and testing them against simulation and an independent package, shows exactly what they assume.
- **Many cutoffs for the trees.** One snapshot gives only a few thousand rows; thirteen give 52,000 and cover a whole year of seasons.
- **Choose on validation, report what happened.** The probability model won on validation and is shipped. The season feature was added after looking at the test, and is reported as exploratory rather than hidden or presented as planned.
- **One thread for sums.** Adding money in parallel can change the last digit, which changes tree splits. One thread makes runs identical.
- **Only new products count.** Recommending what a customer already buys is easy and useless; the evaluation only credits products bought for the first time.
