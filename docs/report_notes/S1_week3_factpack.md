# S1 Week 3 fact pack (Ammar)
Generated: 25 Nov 2026 22:45 (Bahrain, UTC+3) from main at 408d14a (Figures 1–3 and 23 in FP-12; index names in FP-5); updated 26 Nov 2026 18:10 (Figures 29–30 in FP-12, TEST viewing 4032 in FP-3, D7–D8 in FP-9, cloud check in FP-13); refreshed 28 Nov 2026 23:00 for the Saturday consistency pass from main at 491ec9e (FP-4 re-read from docs/sync_now.md, FP-11 integration results from docs/integration_test.md); updated 6 Dec 2026 for Week 4 (FP-5 pgvector line and secret key names: all-MiniLM-L6-v2, 384 dimensions, live DB 6 Dec 02:55; FP-5 Databricks files and the FP-12 pipeline rows: 03_gold_star.sql and the new Figure 25)

Source tags: [live DB] = read-only query on Supabase, 24 Nov 2026 12:42 Bahrain; [repo <path>] = file on main at d453fd3; [git] = git history on origin/main; [Team Trail] = read 24 Nov 2026 12:48; [package 22 Nov] = Week 3 work package figures not re-checked. VERIFY = not confirmed yet.

## FP-1 Repository
- Origin: https://github.com/it8417-group4/it8417-real-estate, branch main [git]
- HEAD and origin/main: d453fd39b80f66b2193e58382d30ccb9bd0e7370 (same commit) at 24 Nov 2026 12:50 [git]
- My repo-local identity: user.name Ammar, user.email 73078128+3mmarz@users.noreply.github.com, GitHub login 3mmarz [git]

## FP-2 Supabase operational objects [live DB]
- agency_listings base tables (5): agent, listing, property, property_interest_summary, viewing [live DB]
- agency_listings views (2): v_listing_activity, v_monthly_viewing_comparison; both have reloptions security_invoker=true [live DB]
- franchise_office base tables (4): prospect, realtor, showing, unit; no views [live DB]
- vector_store base table (1): property_embeddings; no views; no materialized views in any of the three schemas [live DB]
Columns (name type, NOT NULL marked NN):
- agency_listings.property: property_id bigint NN, address text NN, city text NN, property_type text, bedrooms integer, area_sqm numeric, description text NN, construction_year integer, maintenance_notes text, internal_reference text [live DB]
- agency_listings.listing: listing_id bigint NN, property_id bigint NN, agent_id bigint NN, asking_price numeric NN, listed_at date, status text, commission_rate numeric, marketing_notes text [live DB]
- agency_listings.viewing: viewing_id bigint NN, listing_id bigint NN, buyer_name text NN, viewing_date timestamp without time zone NN, duration_minutes integer, offer_made boolean, offered_price numeric, viewing_status text, staff_comment text, internal_followup_code text [live DB]
- agency_listings.property_interest_summary: property_id bigint NN (PK, FK to property), comment_count bigint NN, avg_rating numeric (nullable), favorites_count bigint NN, synced_at timestamp with time zone NN [live DB]
- franchise_office.unit: unit_id bigint NN, street_address text NN, city text NN, property_type text, bedrooms integer, area_sqm numeric, asking_price text NN, agent_name text NN, description text NN, unit_status text, mls_internal_code text, owner_private_notes text [live DB]
- franchise_office.showing: showing_id bigint NN, unit_id bigint NN, prospect_id bigint, shown_at text NN, duration_minutes integer, offer_made text, price_at_viewing numeric, showing_status text, internal_route_code text, staff_private_notes text [live DB]
- Type differences between the schemas: unit.asking_price and showing.shown_at and showing.offer_made are text; unit has agent_name text and no realtor foreign key [live DB]
- Foreign keys, all ON DELETE RESTRICT: listing → agent, listing → property, viewing → listing, property_interest_summary → property, showing → unit, showing → prospect [live DB]
- Unique constraints: agency_listings.agent.email, franchise_office.realtor.work_email [live DB]
- CHECK constraints on property_interest_summary: comment_rating_valid = (comment_count >= 0) AND (avg_rating IS NULL OR (comment_count > 0 AND avg_rating BETWEEN 1 AND 5)); favorites_nonnegative = (favorites_count >= 0) [live DB]
- vector_store.property_embeddings: 18 rows; indexes property_embeddings_pkey and property_embeddings_embedding_hnsw_idx (hnsw, vector_cosine_ops) [live DB]
- Scripts: sql/01_agency_listings.sql, 02_franchise_office.sql, 03_seed_expand.sql, 03_verify_operational.sql, 04_crud_agency.sql, 05_crud_franchise.sql, 06_views.sql, 07_sync_back_target.sql [repo sql/]

## FP-3 Operational row counts
Counted at 24 Nov 2026 12:55:50 Bahrain with sql/03_verify_operational.sql, 99/99 assertions passed, in one read-only transaction that was rolled back; main at 6c95171 [live DB] [repo docs/schema_design.md section 8]. An earlier exact count(*) at 12:42:13 gave the same numbers [live DB].

| table | rows | counted at |
|---|---|---|
| agency_listings.agent | 15 | 24 Nov 12:55 |
| agency_listings.property | 18 | 24 Nov 12:55 |
| agency_listings.listing | 18 | 24 Nov 12:55 |
| agency_listings.viewing | 30 | 24 Nov 12:55 |
| franchise_office.realtor | 15 | 24 Nov 12:55 |
| franchise_office.unit | 18 | 24 Nov 12:55 |
| franchise_office.prospect | 15 | 24 Nov 12:55 |
| franchise_office.showing | 30 | 24 Nov 12:55 |
| **Total, 8 source tables** | **159** | 24 Nov 12:55 |

- Same as the 17 Nov expanded seed total of 159 [live DB] [repo docs/week2_seed_validation.md]
- Viewings added since 17 Nov through the form: none; max(viewing_id) = 4030, count 30 [live DB]
- agency_listings.property_interest_summary: 18 rows (Flow 4 target, not a source table) [live DB]
- TEST rows added later: none at this count (team rule 9: not counted) [live DB]
- TEST viewing 4032 added 26 Nov 2026 18:04 through the Add a viewing form on the cloud URL for Figure 30 (listing 501, viewing_date 26 Nov 2026 18:00, 35 min, no offer, Completed, buyer name "TEST – Figure 30 26 Nov"); agency_listings.viewing 31 → 32, live source total 160 → 161; not counted in Table 2 (team rule 9); Sync now not pressed for it [live DB]

## FP-4 Reference run [repo docs/sync_now.md]
- Job sama_sync_now, run ID 1053638527435998, Mon 23 Nov 2026 11:18–11:22 PM Bahrain, 3 min 56 s; tasks bronze 2 m 3 s, staging 1 m 30 s, gold 22.4 s; all three succeeded [repo docs/sync_now.md]
- Counts taken with databricks/05_layer_counts.sql [repo docs/sync_now.md]
- Bronze: agency_listings__agent 15, __property 18, __listing 18, __viewing 30; franchise_office__realtor 15, __unit 18, __prospect 15, __showing 30; total 159 [repo docs/sync_now.md]
- Staging: stg_property 30, stg_agent 26, stg_viewing 57 [repo docs/sync_now.md]
- Gold: fact_viewing 57, dim_property 30, dim_agent 26, dim_office 2, dim_date 93 [repo docs/sync_now.md]
- map_property 36, map_agent 30, excluded_columns 16 [package 22 Nov] VERIFY (not in the reference-run table)
- Re-read 28 Nov 2026 at 491ec9e: the reference-run table in docs/sync_now.md is unchanged (bronze 159, stg_viewing 57, fact_viewing 57, run ID 1053638527435998); Sama added a code walkthrough only (commit 491ec9e) [repo docs/sync_now.md]
- Cross-check with FP-3: bronze equals the live source count on every one of the 8 tables (159 = 159) [live DB] [repo docs/sync_now.md]
- Live Sync now test on the cloud URL (Warehouse page, Sama (S3)): before 24 Nov 23:37 Bahrain = bronze 159, stg_viewing 57, fact_viewing 57, last run 2026-11-23T20:20:40Z [repo docs/report_notes/img/S3_2026-11-24_fig32_before.png]; "Job finished in 218s"; after = bronze 160, stg_viewing 58, fact_viewing 58, last run 2026-11-24T21:09:54Z (25 Nov 00:09 Bahrain) [repo docs/report_notes/img/S3_2026-11-25_fig33_after.png]; Viewings by office chart [repo docs/report_notes/img/S3_2026-11-25_fig34_agency.png, S3_2026-11-25_fig34_combined.png]; w3-s3-t3 Done 25 Nov 00:25 [Team Trail]
- The +1 is viewing 4031 (listing 508, viewing_date 24 Nov 2026 23:15, 31 min, no offer, Completed), added through the Add a viewing form before the test; live source total 160, agency_listings.viewing 31 at 25 Nov 00:47 [live DB]. Table 2 keeps the reference-run and 24 Nov 12:55 counts (159); the test row is reported separately (team rule 9)

## FP-5 Other roles' named objects [repo docs]
- Databricks: catalog real_estate; schemas bronze, staging, gold [repo databricks/00_setup_catalog.sql]
- Databricks tables: bronze.etl_load_log and the 8 bronze source copies; staging.stg_property, stg_agent, stg_viewing, map_property, map_agent, excluded_columns, etl_step_log, dq_checks; gold.fact_viewing, dim_property, dim_agent, dim_date, dim_office [repo docs/staging_contract.md] [repo docs/star_schema.md]
- Databricks files: 00_setup_catalog.sql, 01_pull_spike.py, 02_extract_bronze.py, 02_staging.py, 03_gold_star.sql (Databricks SQL source since 1 Dec 2026, replacing the 03_gold_star.py JSON export, 50aeea6), 04_analytical_queries.sql, 05_layer_counts.sql, job_sync_now.json; sync_test_job.py removed 1 Dec 2026 (bb009c8) [repo databricks/]
- Databricks job: sama_sync_now, tasks bronze → staging → gold [repo databricks/job_sync_now.json] [repo docs/sync_now.md]
- MongoDB: Atlas cluster RealEstateDB, database real_estate, collections property_interest (_id = PostgreSQL property_id) and inspection_reports; index favorites_desc_id_asc on property_interest and property_id_1 on inspection_reports (mongodb/03_inspection_reports.py) [repo docs/mongo_model.md] [repo docs/decisions.md]
- MongoDB scripts: mongodb/01_import, 02_extend, 03_inspection_reports, 04_crud, 05_aggregations, 06_indexes, 07_sync_back, 08_add_favorite (.py), plus test_*.py [repo mongodb/]
- MongoDB property_interest documents: 18 [package 22 Nov] VERIFY
- pgvector: model all-MiniLM-L6-v2 (sentence-transformers, run locally since 2 Dec 2026), 384 dimensions, L2-normalised, one model and one function (embed() in vector/semantic_search.py) for descriptions and queries; table vector_store.property_embeddings, column vector(384), HNSW cosine index property_embeddings_embedding_hnsw_idx (vector_cosine_ops); live DB 6 Dec 2026 02:55: 18 rows, 384 dimensions, norm 1.0000, model all-MiniLM-L6-v2 [repo docs/embedding_decision.md] [live DB 6 Dec]
- pgvector scripts: vector/01_embed_properties.py, vector/02_search.py, vector/semantic_search.py [repo vector/]
- Streamlit files: app/Home.py; app/pages/1_Operational.py, 2_Data_Quality.py, 3_Warehouse.py, 4_Buyer_Interest.py, 5_Semantic_Search.py [repo app/]
- Secret key names (names only): SUPABASE_POOLER_URL, MONGODB_URI; a [databricks] block with host, http_path, warehouse_id, job_id and an access credential entry [repo .streamlit/secrets.toml.example]

## FP-6 My commits on origin/main since 16 Nov [git]
13 commits by 3mmarz (12 own commits and 1 merged pull request).

| short hash | date | subject | URL |
|---|---|---|---|
| 8dfe9f6 | 23 Nov 2026 | Log shared report document decision and update section leads | https://github.com/it8417-group4/it8417-real-estate/commit/8dfe9f68702b58a160de3a614a100857a684387c |
| c1503d8 | 22 Nov 2026 | S1 Task 8: Week 1-2 report notes with two screenshots | https://github.com/it8417-group4/it8417-real-estate/commit/c1503d8574cd07dd636ddeb6217a01bc3303cd20 |
| 5cbe0a0 | 22 Nov 2026 | S1 Task 6: replace the TBC job in the pipeline diagram with Sama's sama_sync_now | https://github.com/it8417-group4/it8417-real-estate/commit/5cbe0a0939b3ac58a0ce06609c56ed9b5c8413db |
| 10732e7 | 22 Nov 2026 | S1 Task 7: Add a viewing form on the Operational page | https://github.com/it8417-group4/it8417-real-estate/commit/10732e724bf4e868a56589ef6a1dd815a895fe9b |
| d6e3b6e | 22 Nov 2026 | S1 Task 6: make the pipeline diagram readable | https://github.com/it8417-group4/it8417-real-estate/commit/d6e3b6e057e8117cbb9ef7c30dcf3827b3b80636 |
| a5d2a59 | 22 Nov 2026 | S1 Task 6: data pipeline diagram v0 for flows 1-7 | https://github.com/it8417-group4/it8417-real-estate/commit/a5d2a5904d4eab198958757b3b229797f8ccf940 |
| eaf1711 | 22 Nov 2026 | S1 Task 2: CRUD scripts for both schemas and a cross-schema view | https://github.com/it8417-group4/it8417-real-estate/commit/eaf1711c3ddcaa65e0e619371b18588adfb8e778 |
| dfc1132 | 21 Nov 2026 | Add Operational page with schema toggle and listing view (S1 Task 4) | https://github.com/it8417-group4/it8417-real-estate/commit/dfc11327f6fc6090cbdeb917e447a2c54cd8c442 |
| 3ea579b | 21 Nov 2026 | fix(S1): accept unrated buyer comments in Flow 4 target and record S4 approval | https://github.com/it8417-group4/it8417-real-estate/commit/3ea579bf499d05a7c0740ce6cbf8079730c38f89 |
| 89dc9d0 | 18 Nov 2026 | feat(S1): add Flow 4 PostgreSQL sync-back target | https://github.com/it8417-group4/it8417-real-estate/commit/89dc9d0bf5aedc2fbba695838852b6940f8e4492 |
| 4dd17aa | 18 Nov 2026 | docs(S1): add 18 Nov report outline mapped to rubric 8.1 | https://github.com/it8417-group4/it8417-real-estate/commit/4dd17aaa98e08113f675b49389a27a6bd6963e4d |
| 495a9c3 | 18 Nov 2026 | Merge pull request #1 from it8417-group4/s1/seed-expand-2026-11-17 | https://github.com/it8417-group4/it8417-real-estate/commit/495a9c3f3f8c1d70d477dd26d366891b3210d189 |
| e0211a1 | 17 Nov 2026 | S1: Expand 17 Nov source seed with repeatable validation | https://github.com/it8417-group4/it8417-real-estate/commit/e0211a1e26897083d4946ad8dabc9b2bb2383c60 |

- All 11 Week 2 report hashes (e0211a1, dfc1132, eaf1711, 89dc9d0, 3ea579b, 4dd17aa, a5d2a59, d6e3b6e, 5cbe0a0, 10732e7, c1503d8) resolve and are on origin/main [git]

## FP-7 My Team Trail tasks [Team Trail]
| ID | title | status | last evidence comment |
|---|---|---|---|
| w1-s1-t1 | Both operational schemas in Supabase | Done | none |
| w1-s1-t2 | Seed data with planted dirty cases + verification | Done | none |
| w1-s1-t3 | Operational ERD | Done | none |
| w2-s1-t1 | Expand the seed data | Done | 3 comments |
| w2-s1-t2 | CRUD scripts and 2 non-trivial views | Done | done 22 Nov, commit eaf1711 |
| w2-s1-t3 | Sync-back target table (Flow 4) | Done | finalised 21 Nov, S4 approval recorded |
| w2-s1-t4 | Operational dashboard page | Done | 21 Nov follow-up, checks re-run on 53d53bc |
| w2-s1-t5 | Report outline | Done | delivered 18 Nov |
| w2-s1-t6 | Data pipeline diagram draft (flows 1–7) | Done | 22 Nov update, job reference corrected |
| w2-s1-t7 | "Add a viewing" form | Done | done 22 Nov, commit 10732e7 |
| w2-s1-t8 | Report notes and Week 2 Report PDF | Done | 24 Nov: notes on main (c1503d8), Week 2 PDF posted in the team group |
| w3-s1-t1 | Set up the shared report document | Done (23 Nov 23:29) | document created 23 Nov, edit access for the five |
| w3-s1-t2 | Final operational row counts | Done (24 Nov 13:07) | schema_design.md 8 tables, total 159, verifier 99/99, commits 4a87a67, 1b969f9, 4184ab2, counts posted 13:05 |
| w3-s1-t3 | Final pipeline diagram (flows 1–7) | To do, due 26 Nov; the three tasks it waits on are Done (w3-s3-t1, w3-s3-t3, w3-s4-t1) | none |
| w3-s1-t4 | Write 1 Objective and scope | To do, due 26 Nov | none |
| w3-s1-t5 | Write 2.1 Operational PostgreSQL | To do, due 26 Nov | none |
| w3-s1-t6 | Write 6.2 Operational page | To do, due 27 Nov | none |
| w3-s1-t7 | Assemble the report and run the consistency pass | To do, due 29 Nov, waiting | none |
| w3-s1-t8 | Weekly coordinator | To do, due 29 Nov, waiting | none |
| w3-s1-t9 | Tracker check and Week 3 Report PDF | To do, due 29 Nov | none |

## FP-8 Links
- Repository: https://github.com/it8417-group4/it8417-real-estate [git]
- Team Trail task links: https://it8417-team-dashboard.it8417-team-dashboard.workers.dev/#/task/<task ID>, e.g. https://it8417-team-dashboard.it8417-team-dashboard.workers.dev/#/task/w3-s1-t2 [Team Trail]
- Streamlit app: https://it8417-real-estate-aeur5nczrkxyow4fs4wxs7.streamlit.app [repo README.md]

## FP-9 Decisions in my area [repo docs/decisions.md]
| date | decision |
|---|---|
| 15 Nov 2026 | Team: Supabase Session Pooler (IPv4); Databricks PULL via JDBC; full reload on Sync now; MongoDB _id = PostgreSQL property_id |
| 17 Nov 2026 | Expand the eight operational tables additively to 159 rows with a separate transactional script, keeping all Week 1 rows, IDs, columns and constraints |
| 18 Nov 2026 | Flow 4 target agency_listings.property_interest_summary proposed (property_id, comment_count, avg_rating, favorites_count, synced_at) |
| 21 Nov 2026 | S4 approved the Flow 4 column contract in writing |
| 21 Nov 2026 | Only the comment_rating_valid CHECK replaced in production (unrated buyer comments accepted) |
| 21 Nov 2026 | View agency_listings.v_listing_activity added and shown on the Operational page |
| 22 Nov 2026 | CRUD demos sql/04 and sql/05 run on all eight source tables in one transaction and roll back |
| 23 Nov 2026 | Shared report document in Word for the web, edit access for the five members only |
| 24 Nov 2026 | This fact pack is the dated source for named objects, counts and links (D2) |
| 26 Nov 2026 | D7: the add-a-viewing form takes viewing_id = max + 1 under pg_advisory_xact_lock(8417, 7) in one transaction |
| 26 Nov 2026 | D8: Figure 30 uses its own TEST form submission on the cloud URL (viewing 4032), kept; the live Sync now test used viewing 4031 |

## FP-10 Verified references (APA 7th, template pattern), all opened on 24 Nov 2026
| entry | URL | used for |
|---|---|---|
| The PostgreSQL Global Development Group. (n.d.). CREATE VIEW (PostgreSQL 17 documentation). Retrieved November 24, 2026, from https://www.postgresql.org/docs/17/sql-createview.html | https://www.postgresql.org/docs/17/sql-createview.html | security_invoker views, 2.1 |
| The PostgreSQL Global Development Group. (n.d.). 3.4. Transactions (PostgreSQL 17 documentation). Retrieved November 24, 2026, from https://www.postgresql.org/docs/17/tutorial-transactions.html | https://www.postgresql.org/docs/17/tutorial-transactions.html | rolled-back CRUD demos, 2.1 |
| The PostgreSQL Global Development Group. (n.d.). 13.3. Explicit locking (PostgreSQL 17 documentation). Retrieved November 24, 2026, from https://www.postgresql.org/docs/17/explicit-locking.html | https://www.postgresql.org/docs/17/explicit-locking.html | advisory locks (section 13.3.5), 6.2 |
| The PostgreSQL Global Development Group. (n.d.). Appendix A. PostgreSQL error codes (PostgreSQL 17 documentation). Retrieved November 24, 2026, from https://www.postgresql.org/docs/17/errcodes-appendix.html | https://www.postgresql.org/docs/17/errcodes-appendix.html | 23503 foreign_key_violation and 23001 restrict_violation, 2.1 |
| The PostgreSQL Global Development Group. (n.d.). 5.5. Constraints (PostgreSQL 17 documentation). Retrieved November 24, 2026, from https://www.postgresql.org/docs/17/ddl-constraints.html | https://www.postgresql.org/docs/17/ddl-constraints.html | CHECK and foreign keys with ON DELETE RESTRICT, 2.1 |
| Supabase. (n.d.). Connect to your database. Retrieved November 24, 2026, from https://supabase.com/docs/guides/database/connecting-to-postgres | https://supabase.com/docs/guides/database/connecting-to-postgres | session pooler, 1 and 2.1 |
| Streamlit. (n.d.). Secrets management. Streamlit Docs. Retrieved November 24, 2026, from https://docs.streamlit.io/develop/concepts/connections/secrets-management | https://docs.streamlit.io/develop/concepts/connections/secrets-management | st.secrets, 6.2 |
| Streamlit. (n.d.). st.cache_resource. Streamlit Docs. Retrieved November 24, 2026, from https://docs.streamlit.io/develop/api-reference/caching-and-state/st.cache_resource | https://docs.streamlit.io/develop/api-reference/caching-and-state/st.cache_resource | cached connection, 6.2 |
| Streamlit. (n.d.). st.form. Streamlit Docs. Retrieved November 24, 2026, from https://docs.streamlit.io/develop/api-reference/execution-flow/st.form | https://docs.streamlit.io/develop/api-reference/execution-flow/st.form | the Add a viewing form, 6.2 |
| Databricks. (2026). What is the medallion lakehouse architecture? Retrieved November 24, 2026, from https://docs.databricks.com/aws/en/lakehouse/medallion | https://docs.databricks.com/aws/en/lakehouse/medallion | layered warehouse, 1 (page last updated 19 Nov 2026) |
| MongoDB, Inc. (n.d.). Data modeling in MongoDB. MongoDB Docs. Retrieved November 24, 2026, from https://www.mongodb.com/docs/manual/data-modeling/ | https://www.mongodb.com/docs/manual/data-modeling/ | embedded documents, 1 |
| pgvector. (n.d.). pgvector: Open-source vector similarity search for Postgres. GitHub. Retrieved November 24, 2026, from https://github.com/pgvector/pgvector | https://github.com/pgvector/pgvector | vector role and HNSW index, 1 |

- 12 of 12 opened (HTTP 200, no redirects) on 24 Nov 2026. PostgreSQL pages show version 17.12; Streamlit API pages show v1.67.0; MongoDB manual shows 9.0 (current); pgvector install commands show v0.8.7.
- The pg_advisory_xact_lock function itself is listed on the PostgreSQL "System administration functions" page, not on 13.3 VERIFY if 6.2 names the function

## FP-11 Teammate deliveries I depend on
| item | owner | expected | status | evidence path |
|---|---|---|---|---|
| Reference run on the expanded seed | Sama (S3) | Tue 24 Nov | run done 23 Nov; w3-s3-t1 Done 24 Nov 14:26 | docs/sync_now.md [repo] [Team Trail] |
| Warehouse ERD (Figure 24) | Sama (S3) | Tue 24 Nov | w3-s3-t2 Done 24 Nov 14:26 | docs/erd_warehouse.png [repo] [Team Trail] |
| Live Sync now test on the cloud URL | Sama (S3) | Wed 25 Nov | done 24–25 Nov (159→160, 57→58, 57→58, 218 s); w3-s3-t3 Done 25 Nov 00:25 | docs/report_notes/img/S3_2026-11-24_fig32_before.png, S3_2026-11-25_fig33_after.png (commit 4519c36) [repo] [Team Trail] |
| Bronze and staging counts from the reference run | Ahmed (S2) | Tue 24 Nov | w3-s2-t2 Done 24 Nov 21:36 | docs/report_notes/S2_ahmed.md (commit e8add25) [repo] [Team Trail] |
| Databricks secrets on Streamlit Cloud | Mohammed Sami (S5) | Tue 24 Nov | w3-s5-t1 Done 22 Nov | [Team Trail] |
| End-to-end integration test of flows 1–7 | Mohammed Mahmood (S4) | Sat 28 Nov | on main 27 Nov 12:49 (commits f3f667a, 3eda7fe): all 7 flows PASS within their tested scopes. Flow 1 PASS 25 Nov (Sama, S3 evidence); flow 2 PASS 25 Nov, flow 3 PASS 25 Nov, flow 4 PASS 27 Nov (Mohammed Mahmood); flow 5 PASS 25 Nov, flow 6 PASS 17 Nov, flow 7 PASS 24 Nov (Mohammed Sami, S5 evidence); Team Trail status not re-read | docs/integration_test.md [repo] |
| MongoDB script renames | Mohammed Mahmood (S4) | Tue 24 Nov | done 22 Nov: 02_extensions.py and 04_inspection_reports.py removed (duplicates), 03_add_favorite.py renamed 08_add_favorite.py; w3-s4-t1 Done | docs/decisions.md "Week 3 — MongoDB Script Cleanup (S4)", git ls-files mongodb/ [repo] [Team Trail] |

## FP-12 My figures
| figure | file | captured | caption |
|---|---|---|---|
| Operational ERD (repo copy) | docs/erd_operational_v0.png | re-exported 25 Nov 2026 from sql/01, sql/02 and sql/07 (9 tables, 9 PK, 6 FK) | same image as Figure 23 [repo] |
| Figure 23 (Week 3 version, later replaced; image in the git history) | S1_2026-11-25_fig23_erd_operational.png | 25 Nov 2026, docs/generate_operational_erd.py | Figure 23. Operational ERD: agency_listings and franchise_office (captured 25 Nov 2026). [repo] |
| Figure 1 (Week 3 version, later replaced; image in the git history) | S1_2026-11-25_fig01_agency_listings_property.png | 25 Nov 2026, Supabase Table Editor (group account) | Figure 1. The agency_listings schema in Supabase (Table Editor, property table) (captured 25 Nov 2026). [repo] |
| Figure 2 (Week 3 version, later replaced; image in the git history) | S1_2026-11-25_fig02_franchise_office_unit.png | 25 Nov 2026, Supabase Table Editor (group account) | Figure 2. The franchise_office schema in Supabase: unit stores asking_price and agent_name as text (captured 25 Nov 2026). [repo] |
| Figure 3 (Week 3 version, later replaced; image in the git history) | S1_2026-11-25_fig03_v_listing_activity.png | 25 Nov 2026, Supabase SQL Editor, SELECT * FROM agency_listings.v_listing_activity LIMIT 10 (10 rows; listing 508 already shows the form viewing of 24 Nov 23:15) | Figure 3. Result of the view agency_listings.v_listing_activity (joins and aggregation) (captured 25 Nov 2026). [repo] |
| Pipeline diagram (flows 1–7) | docs/pipeline_flows.md (renamed from docs/pipeline_flows_v0.md on 25 Nov) | final 25 Nov 2026; updated 6 Dec 2026 (5c74c27) | all seven flows solid (dated run records in the repo); since 6 Dec the Data Quality page arrow in the flow 7 detail is solid too (Figure 31, cloud, 3 Dec), flows 5 and 6 name all-MiniLM-L6-v2 and the gold build is 03_gold_star.sql [repo] |
| Figure 25 final: data pipeline, flows 1–7 | docs/report_notes/img/S1_2026-12-22_fig25_pipeline.png (source docs/fig25_pipeline.svg; replaces the 25 Nov and 6 Dec exports) | 22 Dec 2026, redrawn from docs/pipeline_flows.md | Figure 25. Data pipeline across PostgreSQL, Databricks, MongoDB, pgvector and Streamlit (flows 1–7) (captured 6 Dec 2026). [repo] |
| Operational page on Streamlit Cloud (Week 2 version, later replaced; image in the git history) | S1_2026-11-21_operational_page_cloud.png | 21 Nov 2026 | Week 2 notes screenshot [git history] |
| Cross-schema view in Supabase | docs/report_notes/img/S1_2026-11-22_cross_schema_view_supabase.png | 22 Nov 2026 | Week 2 notes screenshot [repo] |
| Figure 29 (Week 3 version, later replaced; image in the git history) | S1_2026-11-26_fig29_schema_toggle.png | 26 Nov 2026 ~18:00, Streamlit Cloud URL with the address bar visible (browser tab strip cropped), Operational page, Schema = "Side by side", tab "Viewing vs showing", page zoom 80%; row counts show viewing 31 / showing 30 | Figure 29. Operational page: two-schema comparison toggle (captured 26 Nov 2026). [repo] |
| Figure 30 (Week 3 version, later replaced; image in the git history) | S1_2026-11-26_fig30_add_viewing.png | 26 Nov 2026 18:04, Streamlit Cloud URL with the address bar visible in both panels (browser tab strip cropped); (a) the form filled in, (b) "Viewing 4032 added. agency_listings.viewing now has 32 rows (was 31)." and the new row; panels stacked with a 24 px white gap | Figure 30. Simulated new transaction: adding a viewing through the form (captured 26 Nov 2026). [repo] |

## FP-13 Operational page facts [repo app/pages/1_Operational.py]
- Schema toggle: segmented control "Schema" with options agency_listings, franchise_office and "Side by side"; default agency_listings [repo app/pages/1_Operational.py]
- Tables compared in three tabs: "Property vs unit", "Agent vs realtor", "Viewing vs showing"; plus a row-count section over the eight source tables [repo app/pages/1_Operational.py]
- View shown: agency_listings.v_listing_activity [repo app/pages/1_Operational.py]
- Columns left out of the page: e-mail addresses, phone numbers, licence numbers, buyer and prospect names, internal notes [repo app/pages/1_Operational.py]
- Caching: connection cached with st.cache_resource; query results cached with st.cache_data(ttl=60); a Refresh button clears the query cache [repo app/pages/1_Operational.py]
- Connection: psycopg2 with SUPABASE_POOLER_URL from st.secrets, sslmode=require, connect_timeout=10 [repo app/pages/1_Operational.py]
- Add a viewing form (st.form "add_viewing"): Property and Agent select boxes above the form (only agents with a listing for that property; the Active, newest listing is used); fields Buyer name (up to 80 characters), Date (DD/MM/YYYY, not in the future, not before the listing date), Time (15-minute steps), Duration in minutes (default 30, step 5, above 0 and up to 600), Offer made checkbox, Offered price in BHD (only with an offer, above 0, up to 99,999,999.99); button "Add viewing"; rows saved with status Completed; times in Bahrain time (UTC+3) [repo app/pages/1_Operational.py]
- Duplicate check: the same listing, date and time and buyer name (case-insensitive) is rejected [repo app/pages/1_Operational.py]
- ID rule: new viewing_id = coalesce(max(viewing_id), 0) + 1, taken under pg_advisory_xact_lock(8417, 7) inside a READ WRITE transaction with statement_timeout 10 s and lock_timeout 5 s [repo app/pages/1_Operational.py]
- Success message: "Viewing {id} added. agency_listings.viewing now has {after} rows (was {before})." [repo app/pages/1_Operational.py]
- Cloud check 26 Nov 2026 ~18:00 Bahrain: the app was awake on the Streamlit Cloud URL; Home showed the Supabase PostgreSQL check green (agency_listings.property: 18 rows); the Operational page loaded live data on the cloud (agency_listings.viewing 31, franchise_office.showing 30) [Streamlit Cloud]
