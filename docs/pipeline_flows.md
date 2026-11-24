# Data pipeline: flows 1–7

Final, 25 Nov 2026. Written by Ammar (S1) from `main` at `5dd94bb` (renamed from
`docs/pipeline_flows_v0.md`, 22 Nov, with `git mv`). The seven flows are the brief's section 5.
Object names come from the code and docs in this repository.

How to read the diagrams: a solid arrow means the flow is built **and** a dated record of a run
exists in this repository (the evidence path is in the table and in the evidence section). A
dashed arrow means built in code, run not recorded. The number on an arrow is the flow number
from the brief. The first diagram (Figure 25) shows all seven flows between the four databases
and the app; the second shows flow 7 page by page.

## All seven flows (Figure 25)

```mermaid
flowchart LR
    subgraph SUPA["Supabase PostgreSQL"]
        AL["agency_listings<br/>agent · property · listing · viewing"]
        FO["franchise_office<br/>realtor · unit · prospect · showing"]
        PIS["agency_listings.property_interest_summary<br/>Flow 4 target"]
        PE["vector_store.property_embeddings<br/>pgvector · gemini-embedding-001<br/>1536 dims · HNSW cosine"]
    end

    subgraph DBX["Databricks Free Edition · catalog real_estate"]
        JOB["job sama_sync_now<br/>tasks bronze → staging → gold"]
        BR["bronze<br/>8 tables schema__table · etl_load_log"]
        STG["staging<br/>stg_property · stg_agent · stg_viewing<br/>map_property · map_agent · excluded_columns<br/>etl_step_log · dq_checks"]
        GLD["gold<br/>fact_viewing · dim_property · dim_agent<br/>dim_date · dim_office"]
        JOB -->|"runs in order"| BR
        BR -->|"02_staging.py"| STG
        STG -->|"03_gold_star.py"| GLD
    end

    subgraph MON["MongoDB Atlas · database real_estate"]
        M3[["Flow 3 writers<br/>02_extend.py · 03_inspection_reports.py<br/>08_add_favorite.py · Buyer Interest form"]]
        PI["property_interest<br/>_id = property_id · address · price<br/>buyer_comments · favorites"]
        IR["inspection_reports<br/>property_id · inspector_name · findings"]
    end

    subgraph ST["Streamlit Community Cloud"]
        APP["app: Home · 1_Operational · 2_Data_Quality<br/>3_Warehouse · 4_Buyer_Interest · 5_Semantic_Search"]
    end

    AL -->|"1 · JDBC pull, 02_extract_bronze.py"| BR
    FO -->|"1 · JDBC pull, 02_extract_bronze.py"| BR
    AL -->|"2 · 01_import.py, _id = property_id"| PI
    M3 -->|"3"| PI
    M3 -->|"3"| IR
    PI -->|"4 · totals, 07_sync_back.py"| PIS
    AL -->|"5 · embed"| PE
    PE -->|"6 · top-k, joined back"| AL
    SUPA -->|"7"| APP
    DBX -->|"7 · counts, ETL logs, viewings by office"| APP
    MON -->|"7"| APP
    APP -->|"1 · Sync now, Jobs API run-now"| JOB
    APP -->|"Add a viewing, 1_Operational"| AL
```

Flow 4 totals stay out of the app (decision of 25 Nov in `docs/decisions.md`, from the Week 3
package): Figure 27 and the integration test are the evidence for flow 4.

## Flow 7 in detail: which page reads what

Each page reads its own sources live. Three pages also write: Operational adds a viewing to
`agency_listings.viewing`, Buyer Interest adds comments and favourites to MongoDB (flow 3), and
Sync now on Warehouse starts the Databricks job `sama_sync_now`.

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

    subgraph PAGES["Streamlit pages on Community Cloud"]
        H["Home.py · S5<br/>row-count check of all four databases"]
        P1["1_Operational · S1<br/>schema toggle, listing view, Add a viewing"]
        P2["2_Data_Quality · S2<br/>ETL logs and tests"]
        P3["3_Warehouse · S3<br/>Sync now runs sama_sync_now via Jobs API<br/>row counts before and after · viewings by office"]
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
    S4 -.->|"cloud run not recorded (local 19 Nov)"| P2
    S5 --> P3
    S6 --> H
    S7 --> P3
```

## One line per flow

| Flow | From → To | Named objects | Script or notebook (current names) | Trigger | Owner | Recorded run (date, who, evidence path) | Status |
|---|---|---|---|---|---|---|---|
| 1 | Supabase PostgreSQL → Databricks bronze → staging → gold | The 8 tables of `agency_listings` and `franchise_office` → `real_estate.bronze.<schema>__<table>` → `staging.stg_property`, `stg_agent`, `stg_viewing` (with `map_property`, `map_agent`, `excluded_columns`) → `gold.fact_viewing` with `dim_property`, `dim_agent`, `dim_date`, `dim_office` | [`databricks/02_extract_bronze.py`](../databricks/02_extract_bronze.py), [`databricks/02_staging.py`](../databricks/02_staging.py), [`databricks/03_gold_star.py`](../databricks/03_gold_star.py); job [`databricks/job_sync_now.json`](../databricks/job_sync_now.json) | Job `sama_sync_now` (bronze → staging → gold, no schedule) from the Jobs UI or Sync now on Warehouse | Ahmed (S2): bronze, staging. Sama (S3): gold, job | Reference run 1053638527435998, 23 Nov 2026 23:18–23:22, Sama (S3): 3 min 56 s, bronze 159, stg_viewing 57, fact_viewing 57 ([`sync_now.md`](sync_now.md), "Reference run"). Live test from the cloud page, 24 Nov 23:37 → 25 Nov 00:12, Sama (S3): job 218 s, bronze 159 → 160, stg_viewing 57 → 58, fact_viewing 57 → 58 ([`S3_2026-11-24_fig32_before.png`](report_notes/img/S3_2026-11-24_fig32_before.png), [`S3_2026-11-25_fig33_after.png`](report_notes/img/S3_2026-11-25_fig33_after.png)) | Solid |
| 2 | Supabase PostgreSQL → MongoDB import | `agency_listings.property` plus `listing.asking_price` → `real_estate.property_interest` (`_id` = `property_id`, `address`, `price`) | [`mongodb/01_import.py`](../mongodb/01_import.py) (upsert, keeps the flow 3 fields) | Manual script | Mohammed Mahmood (S4) | 18 Nov 2026 about 20:22, Mohammed Mahmood (S4): re-import, 18 properties, 0 inserted, 18 updated, 18 documents match ([`docs/img/s4_flow2_import.png`](img/s4_flow2_import.png), Figure 1 of [`S4_mahmood.md`](report_notes/S4_mahmood.md)) | Solid |
| 3 | Extend in MongoDB | `property_interest.buyer_comments` (buyer, text, rating) and `favorites`; collection `real_estate.inspection_reports` | [`mongodb/02_extend.py`](../mongodb/02_extend.py), [`mongodb/03_inspection_reports.py`](../mongodb/03_inspection_reports.py), [`mongodb/08_add_favorite.py`](../mongodb/08_add_favorite.py) (renamed from `03_add_favorite.py`, 22 Nov); CRUD, aggregation and indexes in [`04_crud.py`](../mongodb/04_crud.py), [`05_aggregations.py`](../mongodb/05_aggregations.py), [`06_indexes.py`](../mongodb/06_indexes.py) | Manual scripts; comment form and Add to Favorites button on Buyer Interest | Mohammed Mahmood (S4) | 18 Nov 2026 20:38, Mohammed Mahmood (S4): 18 properties, 11 inspection reports, re-run adds no duplicates ([`docs/img/s4_flow3_extensions.png`](img/s4_flow3_extensions.png), Figure 2 of [`S4_mahmood.md`](report_notes/S4_mahmood.md)) | Solid |
| 4 | MongoDB → Supabase PostgreSQL totals | `property_interest` aggregate per property → `agency_listings.property_interest_summary` (`property_id`, `comment_count`, `avg_rating`, `favorites_count`, `synced_at`) | [`mongodb/07_sync_back.py`](../mongodb/07_sync_back.py); target [`sql/07_sync_back_target.sql`](../sql/07_sync_back_target.sql), contract [`sync_back_target.md`](sync_back_target.md) | Manual script, one upsert transaction per refresh | Mohammed Mahmood (S4): writer. Ammar (S1): target table | 18 Nov 2026 18:43 (`synced_at` 15:43:35 UTC), Mohammed Mahmood (S4): 18 rows written ([`docs/img/s4_flow4_supabase.png`](img/s4_flow4_supabase.png), Figure 7 of [`S4_mahmood.md`](report_notes/S4_mahmood.md)); the same 18 rows counted by Ammar (S1) on 24 Nov 12:55 ([`schema_design.md`](schema_design.md), section 8) | Solid |
| 5 | Supabase PostgreSQL → pgvector | `agency_listings.property.description` → `gemini-embedding-001`, 1536 dimensions, `RETRIEVAL_DOCUMENT` → `vector_store.property_embeddings` | [`vector/01_embed_properties.py`](../vector/01_embed_properties.py) (skips unchanged descriptions; HNSW cosine index) | Manual script | Mohammed Sami (S5) | Vectors written 17 Nov 2026 (`embedded_at`), re-run 24 Nov (18 read, 0 embedded, 18 unchanged), Mohammed Sami (S5) ([`S5_2026-11-24_fig11_property_embeddings.png`](report_notes/img/S5_2026-11-24_fig11_property_embeddings.png), [`S5_2026-11-24_fig12_vector_check.png`](report_notes/img/S5_2026-11-24_fig12_vector_check.png), [`S5_2026-11-24_fig13_embed_run.png`](report_notes/img/S5_2026-11-24_fig13_embed_run.png)) | Solid |
| 6 | pgvector → Supabase PostgreSQL enrichment | Search text embedded with `RETRIEVAL_QUERY` → cosine `<=>` top-k on `vector_store.property_embeddings` → joined to `agency_listings.property`, its latest `listing` and that listing's `agent` | [`vector/semantic_search.py`](../vector/semantic_search.py), command line [`vector/02_search.py`](../vector/02_search.py) | Search button on Semantic Search, or the command line | Mohammed Sami (S5) | 24 Nov 2026, Mohammed Sami (S5): "3-bedroom near the beach with a garden", the same top 5 (1018, 1006, 1013, 1003, 1009) from the command line and the cloud page ([`S5_2026-11-24_fig14_cli_search.png`](report_notes/img/S5_2026-11-24_fig14_cli_search.png), [`S5_2026-11-24_fig37_semantic_search.png`](report_notes/img/S5_2026-11-24_fig37_semantic_search.png)) | Solid |
| 7 | All four → Streamlit app | Supabase (both schemas, `v_listing_activity`), Databricks (`staging` and `bronze` logs; counts of the bronze tables, `stg_viewing`, `fact_viewing`; `fact_viewing` by `dim_office`), MongoDB (`property_interest`), pgvector (`property_embeddings`) → the app pages | [`app/Home.py`](../app/Home.py), [`1_Operational`](../app/pages/1_Operational.py) (S1), [`2_Data_Quality`](../app/pages/2_Data_Quality.py) (S2), [`3_Warehouse`](../app/pages/3_Warehouse.py) (S3), [`4_Buyer_Interest`](../app/pages/4_Buyer_Interest.py) (S4), [`5_Semantic_Search`](../app/pages/5_Semantic_Search.py) (S5) | Page load, Refresh, Sync now, Search, forms | Each page owner; Mohammed Sami (S5) deploys | 24 Nov 2026, Mohammed Sami (S5): Home on the cloud URL, all four databases green, 18 rows each ([`S5_2026-11-24_fig28_home_checks.png`](report_notes/img/S5_2026-11-24_fig28_home_checks.png)); 24–25 Nov, Sama (S3): Warehouse Sync now and Viewings by office on the cloud URL (Figures 32–34, [`S3_2026-11-25_fig34_combined.png`](report_notes/img/S3_2026-11-25_fig34_combined.png)); 21 Nov, Ammar (S1): Operational on the cloud ([`S1_2026-11-21_operational_page_cloud.png`](report_notes/img/S1_2026-11-21_operational_page_cloud.png)) | Solid (Data Quality page: cloud run not recorded) |

## Evidence behind each status (25 November 2026)

- **Flow 1.** `docs/sync_now.md`, "Reference run": run 1053638527435998 of `sama_sync_now`, Mon 23 Nov 2026 23:18–23:22 Bahrain, 3 min 56 s, all three tasks succeeded; bronze 159 = the 8 Supabase tables counted on 24 Nov 12:55 (`docs/schema_design.md`, section 8). The live test on the cloud URL (Figures 32–33, 24 Nov 23:37 and 25 Nov 00:12) ran the same job from Sync now in 218 s and raised bronze, `stg_viewing` and `fact_viewing` by one each.
- **Flow 2.** `docs/img/s4_flow2_import.png` (Figure 1 in `docs/report_notes/S4_mahmood.md`), 18 Nov 2026: `01_import.py` read 18 properties and matched 18 documents.
- **Flow 3.** `docs/img/s4_flow3_extensions.png` (Figure 2 in `docs/report_notes/S4_mahmood.md`), 18 Nov 2026 20:38: `02_extend.py` and `03_inspection_reports.py`, 18 properties and 11 inspection reports, no duplicates on re-run.
- **Flow 4.** `docs/img/s4_flow4_supabase.png` (Figure 7 in `docs/report_notes/S4_mahmood.md`): 18 rows in `agency_listings.property_interest_summary` with `synced_at` 18 Nov 2026 15:43:35 UTC; 18 rows again on 24 Nov 12:55 (`docs/schema_design.md`, section 8).
- **Flow 5.** `docs/report_notes/img/S5_2026-11-24_fig11_property_embeddings.png`, `_fig12_vector_check.png` and `_fig13_embed_run.png`: 18 vectors, 1536 dimensions, norm 1.0, HNSW cosine index; re-run on 24 Nov embedded 0 and kept 18.
- **Flow 6.** `docs/report_notes/img/S5_2026-11-24_fig14_cli_search.png` and `_fig37_semantic_search.png`, 24 Nov 2026: the same top 5 from the command line and from the cloud page, each with address, price and agent.
- **Flow 7.** `docs/report_notes/img/S5_2026-11-24_fig28_home_checks.png` (all four databases green on the cloud URL), Figures 32–34 (Warehouse), `docs/report_notes/img/S1_2026-11-21_operational_page_cloud.png` (Operational), `docs/img/s4_buyer_interest_cloud.png` (Buyer Interest, committed 18 Nov), Figure 37 (Semantic Search). Data Quality has only a local screenshot (`docs/report_notes/img/S2_2026-11-19_data_quality_page.png`), so its arrow in the detail diagram stays dashed.
- **Add a viewing.** The +1 in the live test is viewing 4031 (listing 508, 24 Nov 2026 23:15, Completed), added through the form on Operational before Sync now was clicked; it is recorded in `docs/report_notes/S1_week3_factpack.md` (FP-4). Report counts stay at the reference-run figures (159); the test row is reported apart.

## Changes since version 0 (22 Nov)

| Item | Version 0 | Final |
|---|---|---|
| Job `sama_sync_now` and Sync now | Dashed, run not recorded | Solid: reference run 23 Nov, live test 24–25 Nov |
| Viewings-by-office chart from `gold.fact_viewing` and `gold.dim_office` | Dashed, planned | Solid: built on Warehouse (Figure 34, 25 Nov) |
| `property_interest_summary` shown in the app | Dashed, planned | Removed: decided 22 Nov (Week 3 package): the totals stay out of the app; Figure 27 and the integration test are the evidence |
| MongoDB flow 3 script | `03_add_favorite.py` | `08_add_favorite.py` (renamed by Mohammed Mahmood (S4), 22 Nov; `docs/decisions.md`) |
| `[databricks]` secrets on Streamlit Cloud | Missing ("not configured") | Set: Home shows Databricks green on 24 Nov (Figure 28) |
| Layout | Top to bottom | Left to right, one block per platform, for a wide Figure 25 |

## Still open

| Item | Owner | What closes it |
|---|---|---|
| End-to-end integration test of flows 1–7 (`docs/integration_test.md`) | Mohammed Mahmood (S4) | One row per flow with result, tester and date |
| Data Quality page screenshot on the cloud URL | Ahmed (S2) | A dated screenshot of `2_Data_Quality` on Streamlit Cloud |
