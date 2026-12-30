# Validating the analysis

1. **Trace one payment.** Find an order_id that appears twice in payments.csv. Sum paid_cents and compare it with cash_cents in the ledger. Check how joining the payments directly would duplicate the billed amount.
2. **Reconcile totals.** Add $13,836,566.50 and $1,531,493.50. The result should equal $15,368,060.00. The dashboard rounds to whole dollars, so use the ledger for reconciliation.
3. **Check the denominator.** There are 23,783 submitted claims, including 402 pending decisions. Dividing 2,279 by 23,381 answers the question about completed decisions. Counting pending claims as accepted would understate the rate.
4. **Use the dashboard.** Filter to Cedar and Pump, export 43 overdue rows and reset both filters. Switch to the denial tab. Move capacity from 10% to 20%. The model identifies 66 additional denials at the cost of 308 extra reviews.
5. **Explain leakage.** Payment status and age at the snapshot reveal what happened after submission. Neither belongs in the six model inputs. July is excluded so delayed decisions from June are known before the test starts.
6. **Challenge the model.** Change the seed in reporting/simulate.py in a separate working copy, rerun and inspect how metrics change. The regression tests with fixed expected totals will then fail by design. Restore the original seed before reproducing the published results.
7. **Assess limitations.** Both studies use simulated data. Identify assumptions to verify with billing staff before adapting them to real operations. Verify contract adjustments, claim revisions, payment reversals, the daily review budget and the cost of false alerts.
