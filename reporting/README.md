# Healthcare order-to-cash analytics

Of the **$801,709** outstanding for over 60 days, **$614,915** came from 686 orders initially denied with no payment recorded. These simulated balances are a starting point for review, not a forecast of recoveries.

![Dashboard showing open balances and payer denial rates](../docs/dashboard.png)

## Follow the calculation

1. [Generate](simulate.py) 24,000 fictional orders, with at most one initial claim and up to two receipts per order.
2. [Validate](pipeline.py) keys, event dates and monetary units. Stop the run if a receipt has no matching claim.
3. [Aggregate receipts in SQL](ledger.sql) **before** joining to charges. For a $285 sensor kit with receipts of $199.50 and $85.50, the result is one charge of $285 and zero outstanding.
4. Reconcile each balance and compare the source totals against the ledger. Of 23,783 submitted claims, 402 lack a decision. The first-pass denial rate uses the remaining 23,381 decisions.
5. Prioritize balances by open amount and then by age. Review denials, reconcile partial payments and investigate unanswered claims separately.

[Reproduce from the project root](../README.md#reproduce-both-projects) · [Dashboard file](../outputs/Revenue_Cycle_Dashboard.html) · [Power BI measures](../integrations/Measures.dax) · [Databricks SQL](../integrations/databricks.sql)
