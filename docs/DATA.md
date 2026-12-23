# Data

## Source

Online Retail II, donated by Daqing Chen to the UCI Machine Learning Repository (dataset 502, CC BY 4.0). Every invoice line of a UK online shop selling gift-ware, many of whose customers are wholesalers, from 1 December 2009 to 9 December 2011: 1,067,371 lines.

The UCI site is not reachable from the build machines, so the data is taken from the R package `allanvc/onlineretail2` on GitHub, at commit `35b2729b7bb4c46831cb4fb4efde29edd3a8dd7e` (file `data/onlineretail2.rda`, SHA-256 `be2480b1…c6f7`). It is converted once to Parquet. The first line, invoice 489434 at 07:45 on 1 December 2009, and the last, at 12:50 on 9 December 2011, match UCI's description.

`souq check --first-edition` compares the second half with the dataset's first edition (Online Retail, December 2010 to December 2011), from another repository (`aakashsyadav1999/online-retail-dataset`, commit `f6c14b59…`). Line for line they are the same, except one postage line on the last invoice that only the second edition has.

## What cleaning found

| Kind | Lines | Value | What it is |
|---|---|---|---|
| Sales | 1,003,340 | £19.64m | goods sold |
| Counted twice | 22,523 | £377k | 1 to 9 December 2010 appears in both of the workbook's yearly sheets |
| Exact copies | 11,812 | £54k | same invoice, product, description, quantity, time, price and customer |
| Returns | 17,914 | −£716k | invoices starting with C |
| Postage, fees, adjustments | 5,820 | −£72k | postage, Amazon fees, manual adjustments, bad-debt write-offs, test products, gift vouchers |
| Stock moves | 5,962 | £0 | lines with no price or a negative quantity outside a return |

The double count is the important one. Most analyses of this dataset load both sheets and so count £377k of sales in early December 2010 twice: the weekly chart on the page shows it as a spike that never happened. Exact copies are dropped too, though some may be real repeated scans; they are 0.3% of sales either way.

226,761 sales have no customer number. They count in totals, but no customer forecast can use them, so the customer models see 776,579 sales lines from 5,852 customers.

## Splits

| | Cutoff | Forecast window | Training cutoffs |
|---|---|---|---|
| Validation | 11 June 2011 | to 8 September 2011 | every 30 days from 11 June 2010 to 8 March 2011 (10) |
| Test | 10 September 2011 | to 8 December 2011 | every 30 days from 11 June 2010 to 6 June 2011 (13) |

Every training window ends before its cutoff, so no model sees a purchase after the day it forecasts from.
