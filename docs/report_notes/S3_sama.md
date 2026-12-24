# Report notes: Sama (S3), Weeks 1–4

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


## Week 3 (23–29 Nov 2026)

### Reference run
Run 1053638527435998 of sama_sync_now on Mon 23 Nov 2026 succeeded in 3 min 56 s (bronze 2 min 3 s, staging 1 min 30 s, gold 22 s). Every count in the report comes from this run: 159 source rows; stg_property 30, stg_agent 26, stg_viewing 57; fact_viewing 57. The counts per layer are in the "Reference run" table in docs/sync_now.md and Table 8 in the final report; the job run screenshot is Figure 22 (cf1aff9).

### Warehouse ERD
I drew the gold star schema as a Mermaid ERD and exported it as docs/erd_warehouse.png (309e5ad, d453fd3), then removed a misnamed copy, erd_warehouse.png.png (95c79fe).

### Live Sync now test
On 24 Nov 2026 viewing 4031 was added through the Operational form. Sync now on the cloud URL finished in 218 s (ending 00:09 on 25 Nov) and the page showed bronze 159 → 160 and stg_viewing and fact_viewing 57 → 58. Figures 32–34 were captured (4519c36); they are retaken on the redesigned page in Week 4.

### Code and docs
Removed a duplicate wait_for_run and added docstrings to app/pages/3_Warehouse.py (5088ab3), added a code walkthrough to docs/sync_now.md (491ec9e), and added report Figures 4, 5, 6 and 22 (cf1aff9).

## Week 4 (30 Nov – 6 Dec 2026)

### Table 6 fixed
The franchise rows in the shared report now match docs/sync_now.md (unit 18, prospect 15, showing 30), and the caption says 23 Nov 2026 with the run ID. This closed Week 3 task w3-s3-t6.

### Gold notebook re-export
databricks/03_gold_star.py had held notebook JSON since 22 Nov. The gold notebook is a SQL notebook, so I exported it from Databricks as Source file and committed it as databricks/03_gold_star.sql, with the README lines updated and the decision logged (50aeea6).

### run_id fix
I added the task parameter run_id = {{job.run_id}} to the bronze, staging and gold tasks of sama_sync_now. Ahmed's bronze and staging notebooks already read it with dbutils.widgets.get("run_id"), so no notebook had to change. The job was exported again to databricks/job_sync_now.json (07097e1).
Check run 139729159133543 on 1 Dec 2026 (01:04 Bahrain time) succeeded in 3 min 31 s. staging.etl_step_log logged that ID for all five steps (bronze_load, typing, cleansing, dedup, reconciliation) instead of manual-…, and live fact_viewing was 59 (57 plus test viewings 4031 and 4032). It is recorded in docs/sync_now.md as a check only (b8b3e58); the report keeps the reference run.

### Clean-up
Removed the Week 1 prototype (job sama_sync_test_job, table gold.sync_test_log and databricks/sync_test_job.py) and documented the run_id parameter in docs/sync_now.md; decision logged (bb009c8).

### Warehouse chart plan
I checked Ahmed's planned Warehouse and Home charts against gold and replied with corrections: status values are capitalised; offer rate uses Completed viewings in both numerator and denominator; viewings per month counts Completed viewings by year and month, with November marked as partial; the weekday chart is sorted Monday to Sunday; "viewed but no offer" uses 2+ Completed viewings because 3+ returned no rows; offered ÷ asking shows n per bar (Apartment 5, Villa 5, Penthouse 1). The median price per m² (about 548) uses 25 of 30 properties.

### Report
Trimmed 3.6–3.9 from 448 to 399 words and 6.4 from 114 to 89, cited Figures 4–6 in 2.2 and removed the loose A/B/C labels; 3.7 now describes the run_id parameter. Agreed with Ammar that his new Figure 30 TEST viewing is the one I sync for Figures 32–33, so 6.2 and 6.4 name the same viewing.