# Report notes: Sama (S3), Week 1 and Week 2

## Star schema and grain
The warehouse model is a star schema. The grain is fixed: one row in fact_viewing is one agency viewing or one franchise showing (57 rows in total, 27 agency and 30 franchise). The fact table holds keys to four dimensions: dim_property (30 rows), dim_agent (26 rows), dim_date (93 days, one row per day from the first to the last viewing) and dim_office (agency and franchise). The measures are duration_minutes, offer_made, offered_price, price_at_viewing and viewing_status. The dimensions use surrogate keys (property_key, agent_key) and keep the real IDs from staging, so every row can be traced back to Supabase. In Week 1 I drew the first sketch (docs/star_v0.md). In Week 2 it became docs/star_schema.md with the final columns.

## Design decisions
1. offered_price and price_at_viewing stay as two separate measures. price_at_viewing is the asking price and is filled for every viewing. offered_price is the buyer's offer and exists only for the 11 agency viewings with an offer.
2. viewing_status was added to the fact table. Three of the 57 viewings are Scheduled or Cancelled, so the offer rate is calculated over the 54 Completed viewings only. Otherwise the rate would look lower than it really is.
3. Everything is rebuilt on each run with CREATE OR REPLACE TABLE (full reload). The surrogate keys are rebuilt each time, which is fine because the fact table is rebuilt in the same run.
Both decisions are logged in docs/decisions.md.

## How Sync now works
The button on the Warehouse page starts the Databricks job sama_sync_now. The job has three tasks in order: bronze, staging and gold. The run-now call only returns a run_id, so the page asks Databricks for the run status every few seconds until the run ends (timeout 600 seconds). Before the click the page reads four numbers: total rows in the 8 bronze tables, rows in stg_viewing, rows in fact_viewing and the last run time. After a successful run it reads them again and shows Before and After. The button is greyed out while a run is active, and a failed run, a timeout or a query error shows a message and unlocks the button. Measured runs: 381 s from the Jobs UI (bronze 4 m 52 s, staging 1 m 10 s, gold 17 s) and 224 s from the page. Details are in docs/sync_now.md.

## Findings from the analytical queries
- Offer rate by office and month: franchise had a 100% rate in August and 70% in September but only 28.6% in October. Agency ranged from 20% to 66.7%.
- Franchise viewings last a little longer than agency ones (about 37 minutes on Monday and Sunday, against 31 to 36 minutes for agency).
- Franchise offers have no amounts in the source data, so the average offered price can only be calculated for agency viewings.

![Q3: average duration by weekday and office](img/S3_q3_duration_by_weekday.png)