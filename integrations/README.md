# Optional analytics and automation integrations

The runnable implementation uses Python, SQLite and an offline HTML dashboard. These companion files are implementation examples. They have not been deployed in Power BI, Databricks or Microsoft 365.

## Power BI Desktop

1. Create a text parameter named **LedgerPath** containing the full path to outputs/ledger.csv. Create a blank query named **Ledger**. Paste the contents of Ledger.pq into the advanced editor and load the result.
2. Confirm that the denial indicator is numeric and preserves blanks. Add each formula in Measures.dax as a separate measure. Format cash, billed, open and gap as USD, and the rate and share measures as percentages.
3. Make cards for Open USD, Cash USD, Over 60 USD and First Pass Denial Rate. Use payer and product as slicers. Plot aging against Open USD with the unbilled and settled groups excluded. Add a table by order_id with age_days, next_action and Open USD filtered to age_days over 60 and Open USD above zero.
4. With filters cleared, expect 23,381 decisions, 996 follow-ups and a zero reconciliation gap. Summing amount_cents would include unbilled orders. Use billed_cents for recognized claims in this exercise.

## Databricks SQL

Load the three source CSVs into a separate sandbox schema as orders, claims and payments. Use the first row as headers. Inspect inferred dates, integer fields and nulls. Run databricks.sql in that schema to return 12 payer/device groups. The October 30 boundary is the snapshot minus 60 days. A strict less-than comparison excludes day 60. Update the boundary if the snapshot changes.

The grouped query was executed against SQLite for arithmetic and source-to-report checks. Validate dialect, schema and results in Databricks before using it there.

## Excel and Power Automate design

1. In a test workbook, import outputs/follow_up.csv with headers and name the Excel table **FollowUp**. Keep integer USD cents. Save in a test OneDrive or SharePoint location.
2. Save QueueDigest.ts as an Office Script. Its aggregation logic was tested locally with the full queue and an empty queue. It rejects duplicate IDs, nonpositive amounts and ages at or below 60 days.
3. In a manually triggered Power Automate cloud flow, use Excel Online (Business) **Run script** on that workbook. Use the returned count, openUSD, denialCount and denialUSD in a **Compose** action. If count is zero, return an empty-queue message. Keep the trial flow read-only.
4. Inspect run history for 996 rows, $801,709 total, 686 denial reviews and $614,915 associated balance. Import fresh data before each run. The script does not refresh external data or send messages.

A hosted workflow requires a compatible Microsoft account and platform access. The package contains source files, with no PBIX file or deployed cloud flow.
