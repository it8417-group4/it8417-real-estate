# Data pipeline diagram v0: flows 1–7

Shared Week 2 Task 6, written by Ammar (S1) on 22 November 2026 from `main` at `08406d8`.
The job references were checked again on `main` at `10732e7`, after Sama's job export.
Status 25 Nov 2026: final names; runs not yet recorded; final version on Thu 26 Nov.
The seven flows are the brief's section 5. Object names come from the code and docs in this
repository. A name that is not final yet is marked **TBC**, with its owner.

How to read the diagrams: a solid arrow is built and has been run. A dashed arrow is either
planned and not built yet, or built in code with no run recorded yet; its label says which.
The number on an arrow is the flow number from the brief. The first diagram shows all seven
flows between the four databases; the second shows flow 7 page by page.

## All seven flows

```mermaid
flowchart TB
    subgraph SUPA["Supabase PostgreSQL"]
        AL["agency_listings<br/>agent · property · listing · viewing"]
        FO["franchise_office<br/>realtor · unit · prospect · showing"]
        PIS["agency_listings.property_interest_summary<br/>Flow 4 target"]
        PE["pgvector: vector_store.property_embeddings<br/>gemini-embedding-001 · 1536 dims · HNSW cosine"]
    end

    subgraph DBX["Databricks Free Edition · catalog real_estate"]
        BR["bronze<br/>8 tables schema__table · etl_load_log"]
        STG["staging<br/>stg_property · stg_agent · stg_viewing<br/>map_property · map_agent · excluded_columns<br/>etl_step_log · dq_checks"]
        GLD["gold<br/>fact_viewing<br/>dim_property · dim_agent · dim_date · dim_office"]
        JOB["job sama_sync_now (S3)<br/>databricks/job_sync_now.json<br/>tasks bronze → staging → gold · no schedule"]
        BR -->|"02_staging.py"| STG
        STG -->|"03_gold_star.py"| GLD
    end

    subgraph MON["MongoDB Atlas · database real_estate"]
        PI["property_interest<br/>_id = property_id · address · price<br/>buyer_comments · favorites"]
        IR["inspection_reports<br/>property_id · inspector_name · findings"]
    end

    M3[["Flow 3 writers<br/>02_extend.py · 03_add_favorite.py · 03_inspection_reports.py<br/>Buyer Interest comment form and favourites button"]]
    APP["Streamlit app on Community Cloud<br/>Home · 1_Operational · 2_Data_Quality<br/>3_Warehouse · 4_Buyer_Interest · 5_Semantic_Search"]

    AL -->|"1 · JDBC pull"| BR
    FO -->|"1 · JDBC pull"| BR
    AL -->|"2 · import, _id = property_id"| PI
    M3 -->|"3"| PI
    M3 -->|"3"| IR
    PI -->|"4 · totals, 07_sync_back.py"| PIS
    AL -->|"5 · description embedded"| PE
    PE -->|"6 · top-k joined to property, listing, agent"| AL
    SUPA -->|"7"| APP
    DBX -->|"7"| APP
    MON -->|"7"| APP
    APP -.->|"Sync now · Jobs API run-now · in code, run not recorded"| JOB
    JOB -.->|"1 · runs the three notebooks in order · run not recorded"| BR
    GLD -.->|"7 · planned · viewings-by-office chart"| APP
    PIS -.->|"7 · planned · shown in the app"| APP

    classDef notrun stroke-dasharray: 5 5
    class JOB notrun
```

## Flow 7 in detail: which page reads what

Each page reads its own sources live. Two pages also write back: Buyer Interest adds
comments and favourites to MongoDB (flow 3), and Sync now on Warehouse starts the Databricks job
`sama_sync_now`.

```mermaid
flowchart LR
    subgraph SRC["Sources"]
        S1["Supabase<br/>agency_listings · franchise_office · v_listing_activity"]
        S2["pgvector<br/>vector_store.property_embeddings"]
        S3["MongoDB<br/>real_estate.property_interest"]
        S4["Databricks<br/>staging.etl_step_log · excluded_columns · dq_checks<br/>bronze.etl_load_log"]
        S5["Databricks row counts<br/>bronze 8 tables · staging.stg_viewing<br/>gold.fact_viewing · last staging.etl_step_log run"]
        S6["Databricks<br/>bronze.agency_listings__property"]
        S7["Databricks<br/>gold.fact_viewing by gold.dim_office"]
    end

    subgraph PAGES["Streamlit pages"]
        H["Home.py · S5<br/>row-count check of all four databases"]
        P1["1_Operational · S1<br/>schema toggle, listing view"]
        P2["2_Data_Quality · S2<br/>ETL logs and tests"]
        P3["3_Warehouse · S3<br/>Sync now runs sama_sync_now via Jobs API<br/>row counts before and after"]
        P4["4_Buyer_Interest · S4<br/>writes comments and favourites to MongoDB"]
        P5["5_Semantic_Search · S5<br/>enriched similarity search"]
    end

    S1 --> P1
    S1 --> P4
    S1 --> P5
    S1 --> H
    S2 --> P5
    S2 --> H
    S3 --> P4
    S3 --> H
    S4 --> P2
    S5 -.->|"in code, run not recorded"| P3
    S6 --> H
    S7 -.->|"planned · chart"| P3
```

## One line per flow

| Flow | From → to (named objects) | Owner | Script / notebook | Trigger today | Status on 22 Nov 2026 |
|---|---|---|---|---|---|
| 1. PostgreSQL → Databricks | The 8 tables of `agency_listings` and `franchise_office` → `real_estate.bronze.<schema>__<table>` → `real_estate.staging.stg_property`, `stg_agent`, `stg_viewing` → `real_estate.gold.fact_viewing` with `dim_property`, `dim_agent`, `dim_date`, `dim_office` | Ahmed (S2): bronze, staging. Sama (S3): gold, job | [`databricks/02_extract_bronze.py`](../databricks/02_extract_bronze.py), [`databricks/02_staging.py`](../databricks/02_staging.py), [`databricks/03_gold_star.py`](../databricks/03_gold_star.py); job [`databricks/job_sync_now.json`](../databricks/job_sync_now.json) | Notebooks run by hand in Databricks. Job `sama_sync_now` runs the three as tasks bronze → staging → gold; no schedule, started from the Jobs UI or by Sync now | Bronze, staging and gold built; job defined and exported, no end-to-end run recorded yet |
| 2. PostgreSQL → MongoDB import | `agency_listings.property` plus `listing.asking_price` → MongoDB `real_estate.property_interest` (`_id` = `property_id`, `address`, `price`) | Mohammed Mahmood (S4) | [`mongodb/01_import.py`](../mongodb/01_import.py): upsert, safe to re-run, keeps the Flow 3 fields | Manual script | Built |
| 3. Extend in MongoDB | `property_interest.buyer_comments` (buyer, text, rating) and `favorites`; collection `real_estate.inspection_reports` | Mohammed Mahmood (S4) | [`02_extend.py`](../mongodb/02_extend.py), [`03_add_favorite.py`](../mongodb/03_add_favorite.py), [`03_inspection_reports.py`](../mongodb/03_inspection_reports.py); CRUD, aggregation and indexes in [`04_crud.py`](../mongodb/04_crud.py), [`05_aggregations.py`](../mongodb/05_aggregations.py), [`06_indexes.py`](../mongodb/06_indexes.py) | Manual scripts, and the comment form and Add to Favorites button on Buyer Interest | Built |
| 4. MongoDB → PostgreSQL totals | `property_interest` aggregate per property → `agency_listings.property_interest_summary` (`property_id`, `comment_count`, `avg_rating`, `favorites_count`, `synced_at`) | Mohammed Mahmood (S4): writer. Ammar (S1): target table | [`mongodb/07_sync_back.py`](../mongodb/07_sync_back.py); target [`sql/07_sync_back_target.sql`](../sql/07_sync_back_target.sql), contract in [`sync_back_target.md`](sync_back_target.md) | Manual script, one upsert transaction per refresh | Built; no page shows it yet (Week 3) |
| 5. PostgreSQL → pgvector | `agency_listings.property.description` → Gemini `gemini-embedding-001`, 1536 dimensions, `RETRIEVAL_DOCUMENT` → `vector_store.property_embeddings` | Mohammed Sami (S5) | [`vector/01_embed_properties.py`](../vector/01_embed_properties.py): skips unchanged descriptions, HNSW cosine index | Manual script | Built |
| 6. pgvector → PostgreSQL enrichment | Search text embedded with `RETRIEVAL_QUERY` → cosine distance `<=>` top-k on `vector_store.property_embeddings` → joined to `agency_listings.property`, its latest `listing` and that listing's `agent` | Mohammed Sami (S5) | [`vector/semantic_search.py`](../vector/semantic_search.py), command line [`vector/02_search.py`](../vector/02_search.py) | Search button on Semantic Search, or the command line | Built |
| 7. All four → Streamlit | Supabase (both schemas, `v_listing_activity`), Databricks (`staging` and `bronze` logs; row counts of the bronze tables, `stg_viewing` and `fact_viewing`), MongoDB (`property_interest`), pgvector (`property_embeddings`) → the app pages | Each page owner; Mohammed Sami (S5) deploys | [`app/Home.py`](../app/Home.py), [`1_Operational`](../app/pages/1_Operational.py) (S1), [`2_Data_Quality`](../app/pages/2_Data_Quality.py) (S2), [`3_Warehouse`](../app/pages/3_Warehouse.py) (S3), [`4_Buyer_Interest`](../app/pages/4_Buyer_Interest.py) (S4), [`5_Semantic_Search`](../app/pages/5_Semantic_Search.py) (S5) | Page load, Refresh, Sync now, Search, forms | Partly built: the Databricks connection is not set up on Streamlit Cloud; Sync now calls `sama_sync_now` in code, with no run recorded yet |

## Evidence behind each status (22 November 2026)

Three kinds of evidence are kept apart: checked live today, recorded earlier by the owner, and
code in the repository only.

- **Checked live today, on the deployed app.** The Home page health check (00:51 Bahrain time;
  the page prints server time, 21:51 UTC) gave:
  - Supabase `agency_listings.property`: 18 rows.
  - MongoDB `real_estate.property_interest`: 18 documents.
  - pgvector `vector_store.property_embeddings`: 18 rows.
  - Databricks SQL warehouse: **"not configured"**.
  - The Warehouse page stops with a `KeyError` on `st.secrets["databricks"]`. The `[databricks]`
    secrets are therefore missing on Streamlit Cloud.
- **Checked live today, in Supabase.** `agency_listings.property_interest_summary` holds 18 rows.
  This was part of the before/after fingerprints for Week 2 Task 2, at 00:16 Bahrain time.
- **Recorded by the owner.**
  - Bronze 159 → 159 rows; `stg_property` 30, `stg_agent` 26, `stg_viewing` 57. Section 12 of
    [`staging_contract.md`](staging_contract.md), run of 18 November.
  - Gold `dim_property` 30, `dim_agent` 26, `dim_date` 93 days, `dim_office` 2 rows. Source:
    [`star_schema.md`](star_schema.md).
  - `fact_viewing` must have one row per `stg_viewing` row, so 57. Sources: rule D6 of the staging
    contract, and Sama's decision log entry of 22 November, which counts 57 viewings.
- **Gold run time.** The Databricks cell metadata saved in `databricks/03_gold_star.py` shows that
  all five gold cells finished on 22 November at 00:30 Bahrain time. They were committed in
  `08406d8`. This diagram did not query Databricks itself; the deployed app cannot reach it yet.

## Sama's gold dependency

Project Trail showed this task as waiting on two of Sama's tasks: "Gold layer: fact_viewing + 4
dimensions" and "One Databricks job: bronze → staging → gold". Both were checked in the repository.

- **The gold layer names are confirmed.**
  - [`star_schema.md`](star_schema.md) was finalised in `08406d8`. It defines `fact_viewing`
    (one row per viewing or showing) and the four dimensions.
  - `03_gold_star.py` builds exactly those five tables, as `real_estate.gold.*`, from
    `real_estate.staging`. Its cells have been run.
  - The diagram uses these names without TBC.
- **The job is defined; no run of it is recorded yet.** Checked on `main` at `10732e7`.
  - [`databricks/job_sync_now.json`](../databricks/job_sync_now.json), added by Sama in
    `f181c41`, is the export of the job `sama_sync_now`.
  - It has three notebook tasks: `bronze` (`02_extract_bronze`), then `staging` (`02_staging`),
    then `gold` (`03_gold_star`). Each task runs only if the one before it succeeded.
  - It has no schedule, so it runs only from the Jobs UI or the Jobs API, one run at a time.
  - The export holds no job ID. The Warehouse page reads the ID from the `[databricks]` secrets
    and calls Jobs API `run-now`. It then shows row counts before and after the run.
  - The page no longer starts `databricks/sync_test_job.py`. That Week 1 test file is still in
    the repository, but the app does not run it.
  - No end-to-end run is recorded. `docs/sync_now.md` still describes the Week 1 test build and
    has no total duration for this job. Project Trail still shows Sama's job task as To do.
  - The job's arrows are therefore dashed and labelled "run not recorded".

The job name and path are now final, so the diagram no longer marks them TBC.

## TBC and planned items

| Item | Owner | What closes it |
|---|---|---|
| End-to-end run of the job `sama_sync_now` (name and path confirmed in `f181c41`; job ID kept in the `[databricks]` secrets) | Sama (S3) | The job runs end to end from the Jobs UI, and its total duration is noted in `docs/sync_now.md` |
| Sync now runs the real job, with before/after row counts | Sama (S3) | In code since `f181c41`; still open: a successful run from the page |
| Viewings-by-office chart and office filter from `gold.fact_viewing` and `gold.dim_office` | Sama (S3) | `app/pages/3_Warehouse.py` |
| `[databricks]` secrets on Streamlit Cloud | Mohammed Sami (S5), deploy task | Home check for Databricks is green on the deployed app |
| `property_interest_summary` shown in the app | Ammar (S1) | Decided 22 Nov (Week 3 package): the totals stay out of the app; Figure 27 and the integration test are the evidence. |
| "Add a viewing" form (simulated new transaction) | Ammar (S1), stretch: form done 22 Nov (Week 2 Task 7) | `app/pages/1_Operational.py` inserts into `agency_listings.viewing`; still open: the Week 3 demo where Sync now raises the `fact_viewing` count by one |
