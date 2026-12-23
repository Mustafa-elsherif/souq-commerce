# Model card

**What it does.** For each customer of the shop who has bought before a given day, estimates the chance they are still a customer, the chance they buy again in the next 90 days, and what they will spend; and picks ten products they have not bought yet.

**Shipped customer model.** BG/NBD (four parameters) with Gamma-Gamma for order value (three parameters), fitted by maximum likelihood on the customers' purchase days, last purchase and age. Chosen on the June 2011 validation window over gradient-boosted trees and a naive rule.

**Recommender.** Implicit ALS with 64 factors, confidence 1 + 5·log(1 + purchase days), regularisation 5, 12 rounds. Chosen on the June 2011 window over 32 factors and a higher confidence.

**Data.** Online Retail II, cleaned of 22,523 double-counted lines and 11,812 exact copies; 5,852 customers with a number.

**Results on the 90 days from 10 September 2011.** AUC 0.801 for buying again; the tenth of customers expected to spend most made 61% of sales; total sales forecast £1.86m against £2.81m. Recommendations: for 42% of customers, at least one of ten picks was bought. See [evaluation](evaluation.md).

**Known weaknesses.** No seasons: it under-forecasts the autumn by a third. Customers without a number are invisible. Wholesale buyers dominate the top of every list.

**Intended use.** Planning which customers to contact and what to show them. Not for pricing, credit or any decision that treats customers unequally.
