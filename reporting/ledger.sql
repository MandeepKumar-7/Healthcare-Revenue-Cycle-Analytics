-- Aggregate receipts before joining so split payments cannot multiply charges.
WITH receipts AS (
  SELECT order_id, SUM(paid_cents) AS cash_cents, MAX(paid_on) AS last_paid
  FROM payments GROUP BY order_id
), base AS (
  SELECT o.*, c.shipped, c.submitted, c.decided, c.denied,
         c.doc_gap, c.auth_gap, c.coverage_flag, c.first_order,
         CASE WHEN c.submitted IS NULL THEN 0 ELSE o.amount_cents END AS billed_cents,
         COALESCE(r.cash_cents,0) AS cash_cents, r.last_paid,
         CAST(julianday(:as_of)-julianday(c.submitted) AS INTEGER) AS age_days
  FROM orders o LEFT JOIN claims c USING(order_id)
  LEFT JOIN receipts r USING(order_id)
), balances AS (
  SELECT *, billed_cents - cash_cents AS open_cents FROM base
)
SELECT *,
  CASE WHEN submitted IS NULL THEN 'Unbilled'
       WHEN open_cents=0 THEN 'Settled'
       WHEN age_days<=30 THEN '0-30'
       WHEN age_days<=60 THEN '31-60'
       WHEN age_days<=90 THEN '61-90' ELSE '91+' END AS aging,
  CASE WHEN submitted IS NULL THEN 'Check fulfillment'
       WHEN open_cents=0 THEN 'Closed'
       WHEN cash_cents>0 THEN 'Reconcile partial payment'
       WHEN denied=1 THEN 'Review denial'
       WHEN age_days>30 THEN 'Follow up with payer'
       ELSE 'Monitor' END AS next_action
FROM balances ORDER BY order_id
