-- Import orders.csv, claims.csv and payments.csv as tables in a sandbox schema.
-- Select that schema first. Infer numbers as integers and blanks as NULL.
-- Result has one row per payer and device. Snapshot is fixed by the input extracts.
WITH totals AS (
  SELECT order_id, SUM(paid_cents) AS cash FROM payments GROUP BY order_id
), ledger AS (
  SELECT o.order_id, o.payer, o.product, c.submitted, c.denied,
    CASE WHEN c.submitted IS NULL THEN 0 ELSE o.amount_cents END AS billed,
    COALESCE(t.cash, 0) AS cash
  FROM orders AS o
  LEFT JOIN claims AS c ON c.order_id=o.order_id
  LEFT JOIN totals AS t ON t.order_id=o.order_id
)
SELECT payer, product, COUNT(*) AS orders_in_scope,
       COUNT(submitted) AS claim_count, COUNT(denied) AS decisions,
       SUM(denied) AS denial_count,
       ROUND(100.0*SUM(denied)/NULLIF(COUNT(denied),0),2) AS denial_pct,
       SUM(billed) AS billed_cents, SUM(cash) AS cash_cents,
       SUM(billed-cash) AS open_cents,
       SUM(CASE WHEN submitted<'2026-10-30' THEN billed-cash ELSE 0 END) AS over_60_cents
FROM ledger GROUP BY payer, product ORDER BY payer, product;
