# Souq · سوق

Forecasts which customers of an online shop will buy again in the next 90 days and how much they will spend, and suggests products each one has not bought yet, with the reason beside each pick.

[![ci](https://github.com/Mustafa-elsherif/souq-commerce/actions/workflows/ci.yml/badge.svg)](https://github.com/Mustafa-elsherif/souq-commerce/actions/workflows/ci.yml)
[![security](https://github.com/Mustafa-elsherif/souq-commerce/actions/workflows/security.yml/badge.svg)](https://github.com/Mustafa-elsherif/souq-commerce/actions/workflows/security.yml)
[![licence](https://img.shields.io/badge/licence-MIT-ffcf6e)](LICENSE)

Two years of a UK gift shop's invoices: 1,067,371 lines, 5,942 customers and 5,304 product codes. BG/NBD and Gamma-Gamma are written out from the papers, gradient-boosted trees are trained on thirteen monthly snapshots, and implicit ALS learns each customer's taste. Everything is tested on the run-up to Christmas 2011, a window no choice was made on.

[**Open the dashboard**](https://mustafa-elsherif.github.io/souq-commerce/) · [Evaluation](docs/evaluation.md) · [Model card](docs/model_card.md)

![The dashboard over Khan el-Khalili: sales by week, what cleaning found, the customers expected to spend most and the next products to show customer 18102](docs/images/shop.webp)

*Souq* (سوق) is Arabic for a market. The dashboard is glass over Khan el-Khalili, Cairo's old bazaar: a blue enamel street sign from one of its lanes sits in the header, and the bazaar's hanging glass lanterns are out of focus behind every panel. Headings and figures are set in El Messiri, a typeface drawn for Arabic and Latin together, with Nunito Sans for the text.

<p align="center"><img src="docs/images/phone.webp" width="300" alt="The dashboard on a phone"></p>

## What it found

- **The dataset counts nine days twice.** Its workbook's two yearly sheets both hold 1 to 9 December 2010: 22,523 lines and £377k of sales. Most analyses of this data include them.
- **A 2005 model with four parameters ranks customers as well as 300 trees**: AUC 0.801 [0.789–0.813] against 0.795. It was chosen on the June validation window and stayed best on the test.
- **Nothing that ignores the season gets the total right**: every such model forecast about a third too little for the autumn. The tenth of customers each expected to spend most still made about 60% of the sales.
- **Implicit ALS finds what customers will buy for the first time**: for 42% of them, at least one of ten picks was bought, against 30% for the best sellers.

![Of ten suggestions, how many are bought?. Share of picks bought in the next 90 days.](docs/diagrams/results.webp)

| On the 90 days from 10 September 2011 | |
|---|---|
| Customers with a history | 5,256, of whom 44% bought again |
| Ranking who buys again (AUC) | 0.801, BG/NBD; 0.795 trees; 0.688 "like the last 90 days" |
| Sales forecast | £1.86m, against £2.81m actual |
| Top tenth's share of sales | 61% |
| Picks bought, of 10 per customer | 6.9% for ALS, 4.9% for best sellers |

![Ranking quality and forecast totals](docs/results.png)

## Run it

```bash
git clone https://github.com/Mustafa-elsherif/souq-commerce && cd souq-commerce
pip install .
souq fetch                            # the pinned file, checked and converted once (about a minute)
souq check                            # what cleaning found
souq top --top 10                     # who should spend most in the next 90 days
souq customer 12748                   # one customer's forecast and facts
souq recommend 12748                  # products to show them, with reasons
souq top --day 2011-06-11             # as of any other day
python -m http.server --directory docs 8000
```

To repeat the evaluation: `pip install -e ".[dev]"`, `python scripts/evaluate.py` (about 75 seconds), `python scripts/export.py`, `pytest`.

## How it works

![How it works. 1,067,371 lines: Two years of a gift shop. Clean-up: Overlaps, copies, returns and stock moves. 19 facts: About each customer, as of the cutoff day. Two families: BG/NBD from the paper, and boosted trees. Picks: With the reason beside each one.](docs/diagrams/how-it-works.webp)

| Step | File |
|---|---|
| Pinned R data file, converted once, in a locked database | [`data.py`](src/souq/data.py) |
| Overlap, copies, returns, services and stock moves | [`clean.py`](src/souq/clean.py) |
| 19 facts per customer on any cutoff day | [`customers.py`](src/souq/customers.py) |
| BG/NBD and Gamma-Gamma from the papers | [`bgnbd.py`](src/souq/bgnbd.py) |
| Trees and a naive rule | [`model.py`](src/souq/model.py) |
| Popularity, cosine and implicit ALS, with reasons | [`recommend.py`](src/souq/recommend.py) |

See [data](docs/DATA.md), [evaluation](docs/evaluation.md), [architecture](docs/architecture.md), the [model card](docs/model_card.md) and [security](SECURITY.md).

## بالعربية

سوق يتوقع أي عملاء متجر إلكتروني سيشترون مرة أخرى خلال التسعين يوما القادمة وكم سينفقون، ويقترح على كل عميل منتجات لم يشترها من قبل مع سبب كل اقتراح. اكتشف المشروع أن ملف البيانات الشهير يكرر تسعة أيام من ديسمبر 2010 مرتين بقيمة 377 ألف جنيه إسترليني. نموذج احتمالي من عام 2005 بأربعة معاملات فقط رتب العملاء بدقة أشجار القرار نفسها، وكل النماذج التي تتجاهل الموسم توقعت مبيعات أقل بالثلث قبل عيد الميلاد، وهذا منشور بصراحة.

## Credits

Data: Daqing Chen, Online Retail II, UCI Machine Learning Repository (2019), CC BY 4.0, via the `allanvc/onlineretail2` R package. Models: Fader, Hardie and Lee (2005); Hu, Koren and Volinsky (2008). Photographs: a street sign in Khan el-Khalili by Djehouty and glassware in the bazaar by Sarbast T. Hameed, both CC BY-SA 4.0. Typefaces: El Messiri and Nunito Sans, SIL Open Font License. See [CREDITS.md](CREDITS.md). Code: MIT, Mustafa ElSherif.
