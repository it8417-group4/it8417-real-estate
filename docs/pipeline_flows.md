# Data pipeline: flows 1–7

Final, 25 Nov 2026. Written by Ammar (S1) from `main` at `5dd94bb` (renamed from
`docs/pipeline_flows_v0.md`, 22 Nov, with `git mv`). The seven flows are the brief's section 5.
Object names come from the code and docs in this repository.

Updated 6 Dec 2026 for Week 4 by Ammar (S1): flows 5 and 6 now use the local all-MiniLM-L6-v2
model (384 dimensions; Mohammed Sami (S5), 2 Dec, `docs/embedding_decision.md`), the flow 7
evidence is the redesigned cloud pages (Figures 28–37, retaken 23 Dec), the gold build is
`databricks/03_gold_star.sql` (Sama (S3), 1 Dec), and the Data Quality arrow in
the flow 7 detail is solid (Figure 31).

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
        PE["vector_store.property_embeddings<br/>pgvector · all-MiniLM-L6-v2, local<br/>384 dims · HNSW cosine"]
    end

    subgraph DBX["Databricks Free Edition · catalog real_estate"]
        JOB["job sama_sync_now<br/>tasks bronze → staging → gold"]
        BR["bronze<br/>8 tables schema__table · etl_load_log"]
        STG["staging<br/>stg_property · stg_agent · stg_viewing<br/>map_property · map_agent · excluded_columns<br/>etl_step_log · dq_checks"]
        GLD["gold<br/>fact_viewing · dim_property · dim_agent<br/>dim_date · dim_office"]
        JOB -->|"runs in order"| BR
        BR -->|"02_staging.py"| STG
        STG -->|"03_gold_star.sql"| GLD
    end

    subgraph MON["MongoDB Atlas · database real_estate"]
        M3[["Flow 3 writers<br/>02_extend.py · 03_inspection_reports.py<br/>08_add_favorite.py · Buyer Interest form"]]
        PI["property_interest<br/>_id = property_id · address · price<br/>buyer_comments · favorites"]
        IR["inspection_reports<br/>property_id · inspector_name · findings"]
    end

    subgraph ST["Streamlit Community Cloud"]
        APP["app: Home · 1_Operational · 2_Data_Quality<br/>3_Warehouse · 4_Buyer_Interest · 5_Semantic_Search<br/>one design: .streamlit/config.toml · app/ui.py"]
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
        S6["Databricks, home 1006 in three layers<br/>bronze tables · staging tables · gold star"]
        S7["Databricks gold<br/>fact_viewing with its dimensions"]
    end

    subgraph PAGES["Streamlit pages on Community Cloud"]
        H["Home.py · S5<br/>street of homes from gold, story of home 1006"]
        P1["1_Operational · S1<br/>schema toggle, listing view, Add a viewing"]
        P2["2_Data_Quality · S2<br/>ETL logs and tests, one home through three layers"]
        P3["3_Warehouse · S3<br/>Sync now runs sama_sync_now via Jobs API<br/>row counts before and after · viewings by office"]
        P4["4_Buyer_Interest · S4<br/>writes comments and favourites to MongoDB"]
        P5["5_Semantic_Search · S5<br/>local MiniLM search, enriched"]
        SB["Sidebar of every page (ui.py)<br/>is each database awake?"]
    end

    S1 --> P1
    S1 --> P4
    S1 --> P5
    S1 -.-> SB
    S2 --> P5
    S2 -.-> SB
    S3 --> P4
    S3 -.-> SB
    S4 --> P2
    S5 --> P3
    S6 --> P2
    S7 --> P3
    S7 --> H
    S7 -.->|"warehouse state only"| SB
```

## One line per flow

| Flow | From → To | Named objects | Script or notebook (current names) | Trigger | Owner | Recorded run (date, who, evidence path) | Status |
|---|---|---|---|---|---|---|---|
| 1 | Supabase PostgreSQL → Databricks bronze → staging → gold | The 8 tables of `agency_listings` and `franchise_office` → `real_estate.bronze.<schema>__<table>` → `staging.stg_property`, `stg_agent`, `stg_viewing` (with `map_property`, `map_agent`, `excluded_columns`) → `gold.fact_viewing` with `dim_property`, `dim_agent`, `dim_date`, `dim_office` | [`databricks/02_extract_bronze.py`](../databricks/02_extract_bronze.py), [`databricks/02_staging.py`](../databricks/02_staging.py), [`databricks/03_gold_star.sql`](../databricks/03_gold_star.sql); job [`databricks/job_sync_now.json`](../databricks/job_sync_now.json) | Job `sama_sync_now` (bronze → staging → gold, no schedule) from the Jobs UI or Sync now on Warehouse | Ahmed (S2): bronze, staging. Sama (S3): gold, job | Reference run 1053638527435998, 23 Nov 2026 23:18–23:22, Sama (S3): 3 min 56 s, bronze 159, stg_viewing 57, fact_viewing 57 ([`sync_now.md`](sync_now.md), "Reference run"). Live test from the cloud page, 24 Nov 23:37 → 25 Nov 00:12, Sama (S3): job 218 s, bronze 159 → 160, stg_viewing 57 → 58, fact_viewing 57 → 58 (Week 3 screenshots, removed from main in `33da04d` when Figures 32–34 were retaken). Sync now on the redesigned Warehouse page, 4 Dec 2026 08:34 UTC, Sama (S3): job finished in 194 s, counts unchanged at bronze 161, stg_viewing 59, fact_viewing 59 (screenshots removed from main in `77928b2` when Figures 32–34 were retaken). Live test with test viewing 4033 (Figure 30), 13 Dec 2026 16:54 UTC, Sama (S3): job finished in 182 s, bronze 161 → 162, stg_viewing 59 → 60, fact_viewing 59 → 60. Live test on the final design with TEST viewing 4034 (Figure 30), 22 Dec 2026 08:22 UTC, Ahmed (S2): job finished in 178 s, bronze 162 → 163, stg_viewing 60 → 61, fact_viewing 60 → 61; the test row was then deleted and the job run again, so the counts are back at 162, 60 and 60 ([`S3_2026-12-23_fig32_before.png`](report_notes/img/S3_2026-12-23_fig32_before.png), [`S3_2026-12-23_fig33_after.png`](report_notes/img/S3_2026-12-23_fig33_after.png)) | Solid |
| 2 | Supabase PostgreSQL → MongoDB import | `agency_listings.property` plus `listing.asking_price` → `real_estate.property_interest` (`_id` = `property_id`, `address`, `price`) | [`mongodb/01_import.py`](../mongodb/01_import.py) (upsert, keeps the flow 3 fields) | Manual script | Mohammed Mahmood (S4) | 18 Nov 2026 about 20:22, Mohammed Mahmood (S4): re-import, 18 properties, 0 inserted, 18 updated, 18 documents match; re-run 22 Dec 2026, same result ([`S4_2026-12-22_fig26_import.png`](report_notes/img/S4_2026-12-22_fig26_import.png)) | Solid |
| 3 | Extend in MongoDB | `property_interest.buyer_comments` (buyer, text, rating) and `favorites`; collection `real_estate.inspection_reports` | [`mongodb/02_extend.py`](../mongodb/02_extend.py), [`mongodb/03_inspection_reports.py`](../mongodb/03_inspection_reports.py), [`mongodb/08_add_favorite.py`](../mongodb/08_add_favorite.py) (renamed from `03_add_favorite.py`, 22 Nov); CRUD, aggregation and indexes in [`04_crud.py`](../mongodb/04_crud.py), [`05_aggregations.py`](../mongodb/05_aggregations.py), [`06_indexes.py`](../mongodb/06_indexes.py) | Manual scripts; comment form and Add to favourites button on Buyer Interest | Mohammed Mahmood (S4) | 18 Nov 2026 20:38, Mohammed Mahmood (S4): 18 properties, 11 inspection reports, re-run adds no duplicates ([`docs/img/s4_flow3_extensions.png`](img/s4_flow3_extensions.png), Figure 2 of [`S4_mahmood.md`](report_notes/S4_mahmood.md)). TEST comment and favourite through the page, 22 Dec 2026, Ahmed (S2): property 1001 went from 3 to 4 favourites and from 3.3 to 3.8 average rating, then the test data was removed ([`S4_2026-12-23_fig36a_comment_form.png`](report_notes/img/S4_2026-12-23_fig36a_comment_form.png), [`S4_2026-12-23_fig36b_comment_saved.png`](report_notes/img/S4_2026-12-23_fig36b_comment_saved.png)) | Solid |
| 4 | MongoDB → Supabase PostgreSQL totals | `property_interest` aggregate per property → `agency_listings.property_interest_summary` (`property_id`, `comment_count`, `avg_rating`, `favorites_count`, `synced_at`) | [`mongodb/07_sync_back.py`](../mongodb/07_sync_back.py); target [`sql/07_sync_back_target.sql`](../sql/07_sync_back_target.sql), contract [`sync_back_target.md`](sync_back_target.md) | Manual script, one upsert transaction per refresh | Mohammed Mahmood (S4): writer. Ammar (S1): target table | 18 Nov 2026 18:43 (`synced_at` 15:43:35 UTC), Mohammed Mahmood (S4): 18 rows written; re-run 22 Dec 2026, 18 rows ([`S4_2026-12-22_fig27_sync_back.png`](report_notes/img/S4_2026-12-22_fig27_sync_back.png)); the same 18 rows counted by Ammar (S1) on 24 Nov 12:55 ([`schema_design.md`](schema_design.md), section 8) | Solid |
| 5 | Supabase PostgreSQL → pgvector | `agency_listings.property.description` → local `all-MiniLM-L6-v2` (sentence-transformers), 384 dimensions, L2-normalised → `vector_store.property_embeddings` (`vector(384)`; HNSW index `property_embeddings_embedding_hnsw_idx`, `vector_cosine_ops`) | [`vector/01_embed_properties.py`](../vector/01_embed_properties.py) (skips rows whose description and model are unchanged; `--rebuild` re-embeds every row in one transaction) | Manual script | Mohammed Sami (S5) | Rebuild 2 Dec 2026, Mohammed Sami (S5): 18 read, 18 embedded, 0 skipped; 18 rows, 384 dimensions, norm 1.0; a normal re-run embeds 0 ([`S5_2026-12-25_fig11_property_embeddings.png`](report_notes/img/S5_2026-12-25_fig11_property_embeddings.png), [`S5_2026-12-25_fig12b_vector_result.png`](report_notes/img/S5_2026-12-25_fig12b_vector_result.png), [`S5_2026-12-22_fig13_embed_run.png`](report_notes/img/S5_2026-12-22_fig13_embed_run.png); [`S5_sami.md`](report_notes/S5_sami.md), section 12) | Solid |
| 6 | pgvector → Supabase PostgreSQL enrichment | Search text embedded by the same model and function (`embed()` in `vector/semantic_search.py`) → cosine `<=>` top-k on `vector_store.property_embeddings` → joined to `agency_listings.property`, its latest `listing` and that listing's `agent` | [`vector/semantic_search.py`](../vector/semantic_search.py), command line [`vector/02_search.py`](../vector/02_search.py) | Search button on Semantic Search, or the command line | Mohammed Sami (S5) | 5 Dec 2026, Mohammed Sami (S5): "3-bedroom near the beach with a garden", the same top 5 (1006, 1018, 1014, 1007, 1011) from the command line and the redesigned cloud page ([`S5_2026-12-05_fig14_cli_search.png`](report_notes/img/S5_2026-12-05_fig14_cli_search.png)); the same five again on the final design, 22 Dec 2026 ([`S5_2026-12-23_fig37_semantic_search.png`](report_notes/img/S5_2026-12-23_fig37_semantic_search.png)) | Solid |
| 7 | All four → Streamlit app | Supabase (both schemas, `v_listing_activity`), Databricks (`staging` and `bronze` logs; counts of the bronze tables, `stg_viewing`, `fact_viewing`; `fact_viewing` by `dim_office`), MongoDB (`property_interest`, `inspection_reports`), pgvector (`property_embeddings`) → the app pages | [`app/Home.py`](../app/Home.py), [`1_Operational`](../app/pages/1_Operational.py) (S1), [`2_Data_Quality`](../app/pages/2_Data_Quality.py) (S2), [`3_Warehouse`](../app/pages/3_Warehouse.py) (S3), [`4_Buyer_Interest`](../app/pages/4_Buyer_Interest.py) (S4), [`5_Semantic_Search`](../app/pages/5_Semantic_Search.py) (S5) | Page load, Refresh, Sync now, Search, forms | Each page owner; Mohammed Sami (S5) deploys | Every page retaken on the cloud URL in the final structure, 25 Dec 2026 (Semantic Search 23 Dec 2026), Ahmed (S2), each with the four databases awake in the sidebar: Home ([`S5_2026-12-25_fig28a_home.png`](report_notes/img/S5_2026-12-25_fig28a_home.png), [`S5_2026-12-25_fig28b_home_story.png`](report_notes/img/S5_2026-12-25_fig28b_home_story.png)); Operational ([`S1_2026-12-25_fig29_schema_toggle.png`](report_notes/img/S1_2026-12-25_fig29_schema_toggle.png), [`S1_2026-12-23_fig30_add_viewing.png`](report_notes/img/S1_2026-12-23_fig30_add_viewing.png)); Data Quality ([`S2_2026-12-25_fig31a_layers.png`](report_notes/img/S2_2026-12-25_fig31a_layers.png), [`S2_2026-12-25_fig31b_data_quality.png`](report_notes/img/S2_2026-12-25_fig31b_data_quality.png)); Warehouse ([`S3_2026-12-25_fig34a_weekly_combined.png`](report_notes/img/S3_2026-12-25_fig34a_weekly_combined.png), [`S3_2026-12-25_fig34b_weekly_agency.png`](report_notes/img/S3_2026-12-25_fig34b_weekly_agency.png)); Buyer Interest ([`S4_2026-12-25_fig35a_buyer_interest.png`](report_notes/img/S4_2026-12-25_fig35a_buyer_interest.png)); Semantic Search ([`S5_2026-12-23_fig37_semantic_search.png`](report_notes/img/S5_2026-12-23_fig37_semantic_search.png)) | Solid |

## Evidence behind each status (25 November 2026, updated 23 December 2026)

- **Flow 1.** `docs/sync_now.md`, "Reference run": run 1053638527435998 of `sama_sync_now`, Mon 23 Nov 2026 23:18–23:22 Bahrain, 3 min 56 s, all three tasks succeeded; bronze 159 = the 8 Supabase tables counted on 24 Nov 12:55 (`docs/schema_design.md`, section 8). The live test on the cloud URL (24 Nov 23:37 and 25 Nov 00:12, the Week 3 Figures 32–33) ran the same job from Sync now in 218 s and raised bronze, `stg_viewing` and `fact_viewing` by one each. A run on the redesigned Warehouse page on 4 Dec ran it again in 194 s with no new row, so the counts stayed at 161, 59 and 59. The live test of 13 Dec (16:54 UTC, after test viewing 4033 was added, Figure 30; images in the git history) ran it in 182 s and raised bronze, `stg_viewing` and `fact_viewing` by one each, to 162, 60 and 60. The test on the final design (22 Dec 08:22 UTC, TEST viewing 4034) ran it in 178 s, 162 → 163, 60 → 61 and 60 → 61. The same test after the pages were restructured (23 Dec 16:49 UTC; `S3_2026-12-23_fig32_before.png` and `_fig33_after.png`) ran it in 144 s with the same change. Each time viewing 4034 was deleted afterwards and the job run again, so the counts are 162, 60 and 60.
- **Flow 2.** 18 Nov 2026 and again 22 Dec 2026 (`docs/report_notes/img/S4_2026-12-22_fig26_import.png`): `01_import.py` read 18 properties, inserted 0 and matched 18 documents.
- **Flow 3.** `docs/img/s4_flow3_extensions.png` (Figure 2 in `docs/report_notes/S4_mahmood.md`), 18 Nov 2026 20:38: `02_extend.py` and `03_inspection_reports.py`, 18 properties and 11 inspection reports, no duplicates on re-run.
- **Flow 4.** `docs/report_notes/img/S4_2026-12-22_fig27_sync_back.png` (run again on 23 Dec 2026 16:27 UTC after new sample comments; all 18 homes match in both databases): 18 rows in `agency_listings.property_interest_summary` with `synced_at` 22 Dec 2026 06:54 UTC; the first run was on 18 Nov 2026 15:43:35 UTC; 18 rows again on 24 Nov 12:55 (`docs/schema_design.md`, section 8).
- **Flow 5.** `docs/report_notes/img/S5_2026-12-25_fig11_property_embeddings.png` and `_fig12b_vector_result.png`, 25 Dec 2026, and `S5_2026-12-22_fig13_embed_run.png`, 22 Dec 2026: model all-MiniLM-L6-v2, 18 vectors, 384 dimensions, norm 1.0, HNSW cosine index; the `--rebuild` run embedded 18 and a normal re-run embeds 0.
- **Flow 6.** `docs/report_notes/img/S5_2026-12-05_fig14_cli_search.png` (5 Dec 2026) and `S5_2026-12-23_fig37_semantic_search.png` (23 Dec 2026): the same top 5 from the command line and from the cloud page, each with address, price and agent.
- **Flow 7.** Figures 28–37, retaken on the cloud URL in the final structure (23 Dec 2026, address bar visible): Home (28), Operational (29–30), Data Quality (31), Warehouse (32–34), Buyer Interest (35–36) and Semantic Search (37). The earlier captures are in the git history.
- **Add a viewing.** The +1 in the live test is viewing 4031 (listing 508, 24 Nov 2026 23:15, Completed), added through the form on Operational before Sync now was clicked; it is recorded in `docs/report_notes/S1_week3_factpack.md` (FP-4). Report counts stay at the reference-run figures (159); the test row is reported apart. TEST viewing 4033 (6 Dec 2026) was added through the same form and is not in the report counts either. Figure 30 (23 Dec 2026) shows TEST viewing 4034, which was deleted after the test.

## Changes since version 0 (22 Nov)

| Item | Version 0 | Final |
|---|---|---|
| Job `sama_sync_now` and Sync now | Dashed, run not recorded | Solid: reference run 23 Nov, live test 24–25 Nov |
| Viewings-by-office chart from `gold.fact_viewing` and `gold.dim_office` | Dashed, planned | Solid: built on Warehouse (Figure 34, 25 Nov) |
| `property_interest_summary` shown in the app | Dashed, planned | Removed: decided 22 Nov (Week 3 package): the totals stay out of the app; Figure 27 and the integration test are the evidence |
| MongoDB flow 3 script | `03_add_favorite.py` | `08_add_favorite.py` (renamed by Mohammed Mahmood (S4), 22 Nov; `docs/decisions.md`) |
| `[databricks]` secrets on Streamlit Cloud | Missing ("not configured") | Set: Home shows Databricks green on 24 Nov (Figure 28) |
| Layout | Top to bottom | Left to right, one block per platform, for a wide Figure 25 |

## Changes in Week 4 (6 Dec)

| Item | Week 3 final (25 Nov) | Week 4 (6 Dec) |
|---|---|---|
| Embedding model, flows 5 and 6 | The Week 1 external embedding API (history in [`embedding_decision.md`](embedding_decision.md)) | Local `all-MiniLM-L6-v2`, 384 dimensions, one model for descriptions and queries (Mohammed Sami (S5), 2 Dec) |
| Gold build file, flow 1 | `databricks/03_gold_star.py` (notebook export) | `databricks/03_gold_star.sql`, Databricks SQL source (Sama (S3), 1 Dec) |
| Data Quality page in the flow 7 detail | Dashed: cloud run not recorded | Solid: Figure 31 on the cloud URL (Ahmed (S2), 3 Dec) |
| App evidence for flow 7 | Week 3 screenshots | Figures 28–37 retaken on the redesigned pages; one design system in `.streamlit/config.toml` and `app/ui.py` (Ahmed (S2)) |

## Open items

None. Closed since 25 Nov: the end-to-end integration test (`docs/integration_test.md`, all seven flows PASS, Mohammed Mahmood (S4), 27 Nov) and the Data Quality page on the cloud URL (Figure 31, Ahmed (S2), 3 Dec), and the flow 5 details in `docs/integration_test.md` (updated to all-MiniLM-L6-v2, 384 dimensions, 22 Dec).
