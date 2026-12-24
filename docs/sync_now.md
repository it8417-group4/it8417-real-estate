# Sync now

## What it does
Clicking Sync now starts the real Databricks job `sama_sync_now`, which runs three tasks in order: bronze (extract from Supabase), staging (clean and reconcile) and gold (star schema). Before the click, the page shows four numbers as "Now": total rows in the 8 bronze source tables, rows in stg_viewing, rows in fact_viewing, and the time of the last run. After the job finishes, it reads the same four numbers again and shows them next to the old ones as Before and After.

## How it works
1. The page reads the "before" numbers with one SQL query through the Databricks SQL statements API.
2. The click sets a flag in st.session_state that greys out the button, so a second run cannot start while one is active.
3. trigger_job() calls the Jobs API run-now endpoint with the job ID. It only returns a run_id, not the result.
4. wait_for_run() calls runs/get with that run_id every 3 seconds until the life-cycle state is TERMINATED, SKIPPED or INTERNAL_ERROR, or until 600 seconds have passed.
5. If the result state is SUCCESS, the page reads the four numbers again and shows the Before/After table and the time taken.
6. A finally block always switches the flag off, so the button never stays locked.

## The two API calls
- POST /api/2.1/jobs/run-now with the job ID. Returns a run_id.
- GET /api/2.1/jobs/runs/get with the run_id. Returns the life-cycle state and the result state.
The counts are read with a third call, POST /api/2.0/sql/statements, which sends the counts query to the SQL warehouse.

## Where the token and job ID live
Only in .streamlit/secrets.toml locally (git-ignored) and in the Streamlit Cloud Secrets. They are never in the code or in the repo. The Databricks token expires about 28 Feb 2027.

## Run duration
- First run of the job from the Jobs UI: 6 min 21 s in total (bronze 4 m 52 s, staging 1 m 10 s, gold 17 s).
- Run started from the page: 224 s click-to-done. The last run time moved from 2026-11-21T22:00:03Z to 2026-11-21T22:55:41Z. The counts stayed at 159 / 57 / 57 because no new data was added before the click.
- Run from the final design on 22 Dec 2026 with TEST viewing 4034: 178 s, bronze 162 → 163, stg_viewing 60 → 61, fact_viewing 60 → 61. The test row was then deleted and the job run again.
- Same test on the new page structure on 23 Dec 2026 (last run 16:49 UTC): 144 s, the same three changes (report Figures 32 and 33). The test row was deleted and the job run again in 137 s (16:52 UTC), so the counts are back at 162, 60 and 60.
- The 600 s timeout is longer than all of these runs.

## Reference run
Reference run of the job sama_sync_now on Mon 23 Nov 2026, started manually from the Databricks Jobs UI. Run ID: 1053638527435998. Started 11:18 PM, ended 11:22 PM (Bahrain time). Total duration: 3 min 56 s (bronze 2 m 3 s, staging 1 m 30 s, gold 22.4 s). All three tasks succeeded. Counts were taken afterwards with databricks/05_layer_counts.sql. Every row count in the report quotes this run.

| Layer | Table | Rows |
|---|---|---|
| bronze | agency_listings__agent | 15 |
| bronze | agency_listings__listing | 18 |
| bronze | agency_listings__property | 18 |
| bronze | agency_listings__viewing | 30 |
| bronze | franchise_office__prospect | 15 |
| bronze | franchise_office__realtor | 15 |
| bronze | franchise_office__showing | 30 |
| bronze | franchise_office__unit | 18 |
| bronze | total of the 8 tables | 159 |
| staging | stg_property | 30 |
| staging | stg_agent | 26 |
| staging | stg_viewing | 57 |
| gold | fact_viewing | 57 |
| gold | dim_property | 30 |
| gold | dim_agent | 26 |
| gold | dim_office | 2 |
| gold | dim_date | 93 |

## What happens on failure
- If the job ends in any state other than SUCCESS, the page shows "Job ended with: <state>".
- If the run takes longer than 600 s, the page shows "Job ended with: TIMEOUT". The job keeps running in Databricks, only the page stops waiting.
- If an API call or the counts query fails, the page shows "Sync failed: <error type>" and does not crash.
- In every case the button is unlocked again.

## Refresh strategy
Full reload on demand. Every run rebuilds bronze, staging and gold from scratch (CREATE OR REPLACE), triggered only by the button. This fits our data because the whole source is about 159 rows, so a full reload takes minutes and needs no change tracking. Limits: every run repeats all the work, it uses part of the Free Edition daily compute quota, the surrogate keys are rebuilt each time, and there is no history of earlier states.

## Things to know
- Databricks times are UTC; Bahrain is UTC+3.
- Free Edition: one 2XS warehouse and a daily compute quota, so never run the job in a loop.
- Since 1 Dec 2026 each task of sama_sync_now gets the parameter run_id = {{job.run_id}}, so bronze and staging log in staging.etl_step_log the same run ID that run-now returns to the page.
- The Week 1 test job (sama_sync_test_job), its notebook databricks/sync_test_job.py and the table gold.sync_test_log were removed on 1 Dec 2026 (see docs/decisions.md).

## Code walkthrough (app/pages/3_Warehouse.py)

The page reads its Databricks settings (host, token, SQL warehouse ID, job ID) from st.secrets, so none of them is in the code or the repo.

**run_query(sql)** sends one SQL statement to the SQL warehouse through the statements API (POST /api/2.0/sql/statements) and returns the first result row. wait_timeout is 30s so the call waits for the warehouse to wake up instead of returning at once. If the state is not SUCCEEDED, it raises an error, so a failed query is never shown as an empty result.

**run_query_all(sql)** is the same call but returns every row. It feeds the viewings-by-office chart.

**trigger_job()** starts the job sama_sync_now with POST /api/2.1/jobs/run-now and returns the run_id. It does not wait: run-now only says the run started, not whether it finished.

**wait_for_run(run_id, timeout=600)** asks GET /api/2.1/jobs/runs/get for the run every 3 seconds. It stops when the life-cycle state is TERMINATED, SKIPPED or INTERNAL_ERROR and returns the result state (SUCCESS if it worked). If 600 seconds pass first, it returns "TIMEOUT". The timeout only stops the page from waiting; the job keeps running in Databricks. 600 s is longer than the measured runs (about 4 to 6 minutes).

**on_sync_click()** is the button callback. It sets running = True in st.session_state, and the button is drawn with disabled=running, so it is greyed out and a second run cannot start while one is active.

**The Sync now flow.** The page first reads the "before" numbers (before the button code, so they are the state before any run). When the button is clicked, it calls trigger_job() and wait_for_run(). If the result is SUCCESS, it reads the numbers again and shows Before and After. If the result is anything else, it shows "Job ended with: <state>". If any call raises an error, it shows "Sync failed: <error type>". A finally block always sets running back to False, so the button never stays locked, and st.rerun() redraws the page. The result is stored in st.session_state so it survives that rerun.

## Check run (Week 4, 1 Dec 2026) — check only, not the reference run

- Purpose: confirm the new task parameter `run_id = {{job.run_id}}` on all three tasks of `sama_sync_now`.
- Run 139729159133543, started 1 Dec 2026 01:04 (Bahrain), Succeeded in 3 min 31 s.
- `real_estate.staging.etl_step_log` now logs run_id 139729159133543 for every step (bronze_load 8, typing 8, cleansing 8, dedup 3, reconciliation 3 rows) instead of `manual-…`.
- Live fact_viewing after this run: 59 (57 from the reference run plus TEST viewings 4031 and 4032).
- The report keeps every count from reference run 1053638527435998 (Mon 23 Nov 2026); its row counts per layer (Table 8 in the final report) are unchanged.
- Gold notebook committed as source `databricks/03_gold_star.sql` (commit 50aeea6); job export with run_id (commit 07097e1).