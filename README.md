# Diabetes device revenue cycle analytics

Two portfolio projects share one set of synthetic order, claim and receipt records. The first asks where cash is outstanding. The second asks which claims a reviewer should check first. All amounts, organizations, products, flags and outcomes are simulated. No patient data or employer records are used.

[Order-to-cash reporting](reporting/) · [Denial prediction](denial_model/) · [Reproduce the analysis](#reproduce-both-projects)

**Open [the offline dashboard](outputs/Revenue_Cycle_Dashboard.html)** after downloading the repository. It runs locally in a browser. On the first tab, select a payer and device or export the filtered queue. On the second tab, vary the review budget from 5% to 30%.

![Order-to-cash dashboard](docs/dashboard.png)

## Project 1 · Order-to-cash reporting

### Operational question

Which open balances should the billing team investigate first, and how can the team verify the report?

The Python pipeline generates orders and subsequent events, checks the keys and timelines, then loads SQLite. The [SQL query](reporting/ledger.sql) aggregates receipts before joining them to claims. This avoids charging an order twice when two payments arrive. A left join retains unbilled orders. Claims still awaiting a decision remain outside the denial-rate denominator.

| Metric at 29 December 2026 | Result |
|---|---:|
| Orders | 24,000 |
| Submitted / unbilled | 23,783 / 217 |
| Decided / pending | 23,381 / 402 |
| First decisions denied | 2,279 (9.75% rounded to two decimals) |
| Billed | $15,368,060.00 |
| Cash received | $13,836,566.50 |
| Open | $1,531,493.50 |
| Open for over 60 days | $801,709.00 across 996 orders |

### Recommendation for the simulated billing team

Start with the 686 previously denied orders that still show zero cash after 60 days. They account for $614,915 of the aged balance. Review the documentation and authorization flags for those orders. Send the 22 partial payments to reconciliation and the other 288 overdue items to payer follow-up. Open amounts describe exposure. Recoverability is unknown.

The model assumes one initial claim per submitted order, no write-offs, refunds, patient cost-sharing or contractual adjustments, and a maximum of two receipts. A denial may later resolve. Aging starts on submission, so the 60-day threshold is a portfolio rule, independent of contract terms.

## Project 2 · First-pass denial prediction

### Operational question

Given a limited number of manual checks, how many eventual denials appear in the review queue?

[Logistic regression](denial_model/model.py) uses payer and product with one-hot encoding, plus documentation, authorization, coverage and first-order flags. The training set contains 17,704 claims submitted through June 2026. The July gap lets every training decision mature before testing on August–October claims. The simulator resolves the initial decision in 2–21 days. All 3,079 test outcomes are available by the snapshot.

| Metric | Held-out result |
|---|---:|
| Observed denials | 324 / 3,079 (10.52%) |
| ROC AUC | 0.768 |
| 95% bootstrap interval for ROC AUC | 0.740–0.802 |
| Average precision | 0.371 |
| Brier score | 0.080 |
| Precision / recall at 307 reviews | 39.4% / 37.3% |
| Denials found, model / checklist | 121 / 103 |

The checklist ranks the sum of three operational flags, excluding first-order status. Both rankings break ties with the same seeded random values. At 10% capacity the model finds 18 more denials, flags 186 non-denials and misses 203 denials. At 25% capacity the advantage narrows to one case. Compare [all six budgets](outputs/capacity.csv) before deciding whether a model is worth maintaining.

![Denial prediction dashboard](docs/model.png)

### Limits

Capacity is a retrospective fraction of the full test cohort. A daily queue would require a separate day-by-day backtest. The confidence interval resamples paired labels and scores 500 times and conditions on the fitted model. The simulator uses a logistic relationship and a later intercept shift, which favors this model class. Results cannot validate real claims performance, causal prevention or financial savings. The scores support a simulated administrative review exercise only.

## Reproduce both projects

Use Python 3.12. The dashboard and summary metrics are included. Running the pipeline also creates the row-level CSVs locally. To regenerate them, open a terminal in the extracted folder.

```powershell
# Windows PowerShell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

```bash
# Linux or macOS
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py
.venv/bin/python -m unittest discover -s tests -v
```

The run uses a fixed seed and overwrites generated files in outputs. It requires no API credentials. Automated tests check reconciliation, duplicate IDs, orphan receipts, invalid dates, overpayments, aging, reporting query parity, temporal separation and ranking performance.

## Data guide

| File under outputs | Grain and fields |
|---|---|
| orders.csv | One order per order_id. Order date, device, payer and amount in integer US cents. |
| claims.csv | One initial claim per submitted order. Shipping and submission dates, four binary flags, decision date and denial indicator. A blank denial is pending, 0 is accepted and 1 is denied. |
| payments.csv | One receipt per receipt_id. Multiple rows may share order_id. |
| ledger.csv | One row per order. Billed, received and open cents, days since submission, age band and action. The dates of unsubmitted claims are blank. |
| follow_up.csv | Positive balances aged over 60 days, sorted by balance descending and then age. |
| test_scores.csv | One test claim with model score, ranks, features and outcome for evaluation. Lower rank numbers receive priority. |
| coefficients.csv | Fitted log-odds weights. Compare differences within each one-hot feature group. |
| metrics.json | Reconciliation totals in cents, model statistics and capacity results. |

See [integration notes](integrations/README.md) for Power BI, Databricks SQL and the proposed Power Automate flow. See [validation steps](docs/review.md) to explore the implementation.
