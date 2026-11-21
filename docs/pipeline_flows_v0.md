# Data pipeline diagram v0: flows 1–7

Shared Week 2 Task 6, written by Ammar (S1) on 22 November 2026 from `main` at `08406d8`.
The seven flows are the brief's section 5. Object names come from the code and docs in this
repository. A name that is not final yet is marked **TBC**, with its owner.

How to read the diagram: a solid arrow is built and has been run; a dashed arrow is planned
and not built yet. The number on an arrow is the flow number from the brief.

```mermaid
flowchart LR
    subgraph SUPA["Supabase PostgreSQL · operational"]
        direction TB
        AL["agency_listings<br/>agent · property · listing · viewing"]
        FO["franchise_office<br/>realtor · unit · prospect · showing"]
        PIS["agency_listings.property_interest_summary<br/>Flow 4 target"]
    end

    subgraph VEC["Supabase pgvector · vector"]
        PE["vector_store.property_embeddings<br/>gemini-embedding-001 · 1536 dims · HNSW cosine"]
    end

    subgraph DBX["Databricks Free Edition · catalog real_estate"]
        direction TB
        BR["bronze<br/>8 tables schema__table · etl_load_log"]
        STG["staging<br/>stg_property · stg_agent · stg_viewing<br/>map_property · map_agent · excluded_columns<br/>etl_step_log · dq_checks"]
        GLD["gold<br/>fact_viewing<br/>dim_property · dim_agent · dim_date · dim_office"]
        TEST["sync_test_job.py<br/>gold.sync_test_log · Week 1 test job"]
        JOB["one job: bronze → staging → gold<br/>databricks/job_sync_now.json · TBC (S3)"]
        BR -->|"02_staging.py"| STG
        STG -->|"03_gold_star.py"| GLD
    end

    subgraph MON["MongoDB Atlas · database real_estate"]
        direction TB
        PI["property_interest<br/>_id = property_id · address · price<br/>buyer_comments · favorites"]
        IR["inspection_reports<br/>property_id · inspector_name · findings"]
    end

    M3[["Flow 3 writers<br/>mongodb/02_extend.py · 03_add_favorite.py<br/>03_inspection_reports.py"]]

    subgraph APP["Streamlit Community Cloud · app/"]
        direction TB
        HOME["Home.py<br/>live check of all four"]
        P1["1_Operational"]
        P2["2_Data_Quality"]
        P3["3_Warehouse · Sync now"]
        P4["4_Buyer_Interest"]
        P5["5_Semantic_Search"]
    end

    AL -->|"1 · JDBC pull, session pooler"| BR
    FO -->|"1"| BR
    AL -->|"2 · import, _id = property_id"| PI
    M3 -->|"3"| PI
    M3 -->|"3"| IR
    P4 -->|"3 · comment form, favourites"| PI
    PI -->|"4 · totals per property, 07_sync_back.py"| PIS
    AL -->|"5 · property.description embedded"| PE
    PE -->|"6 · cosine top-k joined to property, listing, agent"| AL
    AL -->|"7"| P1
    FO -->|"7"| P1
    STG -->|"7 · SQL warehouse"| P2
    P3 -->|"Sync now · Jobs API run-now"| TEST
    TEST -->|"7 · last run before and after"| P3
    PI -->|"7"| P4
    AL -->|"7"| P4
    PE -->|"7 · enriched matches"| P5

    P3 -.->|"planned · Sync now runs the real job"| JOB
    JOB -.->|"planned · bronze, staging, gold in order"| BR
    GLD -.->|"7 · planned · viewings-by-office chart"| P3
    PIS -.->|"7 · planned · sync-back shown in the app"| APP
    P1 -.->|"planned · add a viewing form"| AL

    classDef planned stroke-dasharray: 5 5
    class JOB planned
```

## One line per flow

| Flow | From → to (named objects) | Owner | Script / notebook | Trigger today | Status on 22 Nov 2026 |
|---|---|---|---|---|---|
| 1. PostgreSQL → Databricks | The 8 tables of `agency_listings` and `franchise_office` → `real_estate.bronze.<schema>__<table>` → `real_estate.staging.stg_property`, `stg_agent`, `stg_viewing` → `real_estate.gold.fact_viewing` with `dim_property`, `dim_agent`, `dim_date`, `dim_office` | Ahmed (S2): bronze, staging. Sama (S3): gold, job | [`databricks/02_extract_bronze.py`](../databricks/02_extract_bronze.py), [`databricks/02_staging.py`](../databricks/02_staging.py), [`databricks/03_gold_star.py`](../databricks/03_gold_star.py) | Notebooks run by hand in Databricks. Planned: one job, `databricks/job_sync_now.json` (**TBC**, S3), started by Sync now | Bronze and staging built; gold built; the job is **TBC** |
| 2. PostgreSQL → MongoDB import | `agency_listings.property` plus `listing.asking_price` → MongoDB `real_estate.property_interest` (`_id` = `property_id`, `address`, `price`) | Mohammed Mahmood (S4) | [`mongodb/01_import.py`](../mongodb/01_import.py): upsert, safe to re-run, keeps the Flow 3 fields | Manual script | Built |
| 3. Extend in MongoDB | `property_interest.buyer_comments` (buyer, text, rating) and `favorites`; collection `real_estate.inspection_reports` | Mohammed Mahmood (S4) | [`02_extend.py`](../mongodb/02_extend.py), [`03_add_favorite.py`](../mongodb/03_add_favorite.py), [`03_inspection_reports.py`](../mongodb/03_inspection_reports.py); CRUD, aggregation and indexes in [`04_crud.py`](../mongodb/04_crud.py), [`05_aggregations.py`](../mongodb/05_aggregations.py), [`06_indexes.py`](../mongodb/06_indexes.py) | Manual scripts, and the comment form and Add to Favorites button on Buyer Interest | Built |
| 4. MongoDB → PostgreSQL totals | `property_interest` aggregate per property → `agency_listings.property_interest_summary` (`property_id`, `comment_count`, `avg_rating`, `favorites_count`, `synced_at`) | Mohammed Mahmood (S4): writer. Ammar (S1): target table | [`mongodb/07_sync_back.py`](../mongodb/07_sync_back.py); target [`sql/07_sync_back_target.sql`](../sql/07_sync_back_target.sql), contract in [`sync_back_target.md`](sync_back_target.md) | Manual script, one upsert transaction per refresh | Built; no page shows it yet (Week 3) |
| 5. PostgreSQL → pgvector | `agency_listings.property.description` → Gemini `gemini-embedding-001`, 1536 dimensions, `RETRIEVAL_DOCUMENT` → `vector_store.property_embeddings` | Mohammed Sami (S5) | [`vector/01_embed_properties.py`](../vector/01_embed_properties.py): skips unchanged descriptions, HNSW cosine index | Manual script | Built |
| 6. pgvector → PostgreSQL enrichment | Search text embedded with `RETRIEVAL_QUERY` → cosine distance `<=>` top-k on `vector_store.property_embeddings` → joined to `agency_listings.property`, its latest `listing` and that listing's `agent` | Mohammed Sami (S5) | [`vector/semantic_search.py`](../vector/semantic_search.py), command line [`vector/02_search.py`](../vector/02_search.py) | Search button on Semantic Search, or the command line | Built |
| 7. All four → Streamlit | Supabase (both schemas, `v_listing_activity`), Databricks (`staging` and `bronze` logs, `gold.sync_test_log`), MongoDB (`property_interest`), pgvector (`property_embeddings`) → the app pages | Each page owner; Mohammed Sami (S5) deploys | [`app/Home.py`](../app/Home.py), [`1_Operational`](../app/pages/1_Operational.py) (S1), [`2_Data_Quality`](../app/pages/2_Data_Quality.py) (S2), [`3_Warehouse`](../app/pages/3_Warehouse.py) (S3), [`4_Buyer_Interest`](../app/pages/4_Buyer_Interest.py) (S4), [`5_Semantic_Search`](../app/pages/5_Semantic_Search.py) (S5) | Page load, Refresh, Sync now, Search, forms | Partly built: the Databricks connection is not set up on Streamlit Cloud, and Sync now still runs the test job |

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
- **The job is not built yet.**
  - `databricks/job_sync_now.json` (the job definition named in the work package) is not in the
    repository.
  - The Warehouse page still starts `databricks/sync_test_job.py`, which only writes a timestamp
    to `gold.sync_test_log`.
  - The job is therefore drawn dashed and marked **TBC (S3)**.

The task's definition of done allows names that are not final to be marked TBC. The open job
therefore does not stop this draft.

## TBC and planned items

| Item | Owner | What closes it |
|---|---|---|
| Name and ID of the bronze → staging → gold job | Sama (S3) | `databricks/job_sync_now.json` exported; then replace TBC here |
| Sync now runs the real job, with before/after row counts | Sama (S3) | `app/pages/3_Warehouse.py` points at the real job |
| Viewings-by-office chart and office filter from `gold.fact_viewing` and `gold.dim_office` | Sama (S3) | `app/pages/3_Warehouse.py` |
| `[databricks]` secrets on Streamlit Cloud | Mohammed Sami (S5), deploy task | Home check for Databricks is green on the deployed app |
| `property_interest_summary` shown in the app | Week 3 plan, page owner TBC | A page reads `agency_listings.property_interest_summary` |
| "Add a viewing" form (simulated new transaction) | Ammar (S1), stretch, moves to Week 3 if not started | `app/pages/1_Operational.py` inserts into `agency_listings.viewing`; Sync now then raises the `fact_viewing` count by one |
