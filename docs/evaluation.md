# Evaluation

Every model forecasts, from the morning of a cutoff day, what each customer with a purchase history will do in the next 90 days. Choices were made on the window from 11 June 2011; the window from 10 September 2011, which runs into Christmas, is the test. Intervals are 95% bootstrap intervals over customers. `python scripts/evaluate.py` repeats it in about 75 seconds; two runs give identical files, and the CI compares a fresh run within 1%.

## Who buys again

| Model | AUC, validation | AUC, test | Forecast share buying | Actual |
|---|---|---|---|---|
| Next 90 days like the last 90 | 0.715 | 0.688 | 36% | 44% |
| **BG/NBD and Gamma-Gamma** | **0.824** | **0.801** [0.789–0.813] | 36% | 44% |
| Gradient-boosted trees | 0.808 | 0.795 [0.783–0.808] | 33% | 44% |
| Trees with the window's season* | 0.813 | 0.795 | 48% | 44% |

The probability model was chosen because it ranked best on the validation window, and it stayed best on the test. With four parameters fitted in a second, it ranks customers as well as 300 trees trained on 19 facts over 13 snapshots. The trees were better calibrated on the validation window (calibration error 0.027 against 0.073), but no model foresaw how many customers would come back before Christmas.

## How much they spend

| Model | Forecast | Actual | Mean error per customer | Top tenth's share of sales |
|---|---|---|---|---|
| Next 90 days like the last 90 | £1.83m | £2.81m | £416 | 56% |
| **BG/NBD and Gamma-Gamma** | **£1.86m** | £2.81m | £393 | **61%** [54–66%] |
| Trees | £1.71m | £2.81m | £386 | 60% |
| Trees with the window's season* | £2.65m | £2.81m | £422 | 59% |

Every model fitted without a sense of the season forecast a third too little: the autumn is this shop's busiest time. The tenth of customers each model expected to spend most still accounted for about 60% of the real sales, so the ranking is useful even when the total is not.

![Ranking quality and forecast totals](results.png)

\* The season feature (the day of the year a window starts) was added after a first look at the test window showed every model forecasting too little. It brings the total within 6%, but because it was chosen after seeing the test, treat that row as exploratory. On the June validation window it overshot by 33%.

## What to show next

For the 2,192 customers who bought at least one product in the test window that they had never bought before, ten products each were picked from those they had not bought:

| Recommender | One or more bought | Picks bought | Share of their new products found |
|---|---|---|---|
| Most bought lately | 30% | 4.9% | 2.2% |
| Bought by similar customers (cosine) | 36% | 6.1% | 3.5% |
| **Implicit ALS** (64 factors, chosen on validation) | **42%** | **6.9%** | **4.0%** |

These customers bought many new products each, so finding 4% of them with ten picks is a hard target; one pick in fifteen being bought is the useful number.

## Limits

- One shop, mostly wholesale customers, 2009–11.
- The 90-day window is long; a weekly campaign would need a shorter one.
- Spend is counted before returns; returns enter only as a fact about each customer (the share of their purchases sent back).
- A probability of buying is not a reason to treat a customer differently on price or service.
