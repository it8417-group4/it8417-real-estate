# IT8417 Multi-Database Integration Project – Real Estate Listings (Group 4)

Two real estate offices (an agency and a franchise) keep their own listings, agents and viewings, with duplicates and dirty data between them (brief Appendix H).
We integrate them across four databases: **Supabase PostgreSQL** (operational source), **Databricks** (bronze → staging → gold warehouse), **MongoDB Atlas** (buyer interest documents) and **pgvector** (semantic search over property descriptions).
A **Streamlit dashboard** shows live health checks for all four databases, both operational schemas side by side with an add-a-viewing form, data quality, the warehouse with a "Sync now" button, buyer interest from MongoDB, and semantic search.

## Quick links

- Repository: https://github.com/it8417-group4/it8417-real-estate
- Live dashboard: https://it8417-real-estate-aeur5nczrkxyow4fs4wxs7.streamlit.app
  (Private app: sign in with the group account; steps under [Streamlit dashboard](#streamlit-dashboard).)

## Marker access

All platforms use the **single group account `it8417.group4@gmail.com`**.
The password is handed over as the tutor specifies and is **not** in this repository.

---

## Supabase PostgreSQL

**What it holds**
The operational source data: two normalised schemas with deliberate cross-schema duplicates and dirty data for the ETL to clean.

**How the tutor gets in**
Sign in at https://supabase.com/dashboard with the group account and open the project: ref `wydljapyvksttaylmzfj`, region `eu-north-1`, connection via the session pooler. Use the Table Editor or SQL Editor.

**Named objects**
- Schema `agency_listings`: `agent`, `property`, `listing`, `viewing`, plus the Flow 4 target `property_interest_summary` (written by the MongoDB sync-back, not a source table)
- Views: `agency_listings.v_listing_activity` and `agency_listings.v_monthly_viewing_comparison` (both `security_invoker`)
- Schema `franchise_office`: `realtor`, `unit`, `prospect`, `showing`
- Connection used by Databricks, the dashboard and scripts: the **session pooler** (IPv4); see `docs/data_path.md`
- Design and ERD: `docs/schema_design.md`, `docs/erd_operational_v0.png`

**How to run it**
Scripts in `sql/`: `01_agency_listings.sql` and `02_franchise_office.sql` (schemas and Week 1 seed), `03_seed_expand.sql` (Week 2 seed to 159 rows), `03_verify_operational.sql` (read-only checks and per-table counts), `04_crud_agency.sql` and `05_crud_franchise.sql` (CRUD demos that roll back), `06_views.sql` (the two views), `07_sync_back_target.sql` (Flow 4 target). Run them in the Supabase SQL Editor in that order; 01, 02 and 03 are non-destructive and safe to re-run.

Verifier from a terminal (every non-empty `passed` value must be `t`):

```bash
psql "<SUPABASE_POOLER_URL>" -f sql/03_verify_operational.sql
```

**Owner**
Ammar (S1)

**Row counts**
159 rows in the 8 source tables on 24 Nov 2026 (agent 15, property 18, listing 18, viewing 30; realtor 15, unit 18, prospect 15, showing 30), plus 18 in `property_interest_summary`. Counted with `sql/03_verify_operational.sql` (99/99 checks passed); the table and the expanded seed are in `docs/schema_design.md`, sections 6 and 8.

---

## pgvector

**What it holds**
One 384-dimension embedding per property description (`all-MiniLM-L6-v2` run locally with sentence-transformers, L2-normalised), used to search properties by meaning.

**How the tutor gets in**
Same Supabase project as above (SQL Editor). The search itself is on the dashboard's **Semantic Search** page.

**Named objects**
- Extension `vector`, installed in schema `extensions`
- Table `vector_store.property_embeddings` (`property_id` → `agency_listings.property`, `description`, `description_hash`, `embedding vector(384)`, `model`, `embedded_at`)
- Index `property_embeddings_embedding_hnsw_idx` (HNSW, `vector_cosine_ops`, matching the `<=>` cosine distance used by the search)
- Search module: `vector/semantic_search.py` (one SQL statement: nearest k by cosine distance, then the property, its most recent listing and that listing's agent from `agency_listings`)
- Decisions: model in `docs/embedding_decision.md`; HNSW index in `docs/decisions.md` (24 Nov 2026)

**How to run it**
- Embed new or changed descriptions (re-runnable; unchanged rows are skipped by hash and model): `python vector/01_embed_properties.py`
- After a change of model or dimension, replace every stored vector and rebuild the index: `python vector/01_embed_properties.py --rebuild` (deletes the old vectors)
- Search from the command line: `python vector/02_search.py "3-bedroom near the beach with a garden"`
- Both read `SUPABASE_POOLER_URL` from `.streamlit/secrets.toml`. No embedding API or key is used; the first run downloads the model weights (about 90 MB) from Hugging Face.
- Check in the SQL Editor (expected: 18 rows, 384 dimensions, norm 1.0):
  `SELECT count(*), min(vector_dims(embedding)), round(min(vector_norm(embedding))::numeric, 4), round(max(vector_norm(embedding))::numeric, 4) FROM vector_store.property_embeddings;`

**Owner**
Mohammed Sami (S5)

**Status**
- 18 of 18 `agency_listings.property` descriptions embedded (24 Nov 2026).
- Embeddings are refreshed by running `01_embed_properties.py`; Sync now does not re-embed. Run it after any description is added or changed.
- Known limitation: an embedding is kept if its property's description later becomes NULL.

---

## Databricks

**What it holds**
The warehouse: a raw copy of both Supabase schemas (bronze), typed, cleansed and de-duplicated data (staging), and a star schema for analysis (gold).

**How the tutor gets in**
Sign in to the group's Databricks Free Edition workspace https://dbc-4dcc7087-092e.cloud.databricks.com with the group account. Use Catalog Explorer → catalog `real_estate`, or the SQL Editor on the SQL warehouse "Serverless Starter Warehouse".

**Named objects**
- Catalog `real_estate` with schemas `bronze`, `staging`, `gold` (`databricks/00_setup_catalog.sql`)
- Bronze: `bronze.<schema>__<table>` for all 8 source tables, e.g. `bronze.agency_listings__property`, `bronze.franchise_office__unit`; load log `bronze.etl_load_log`
- Staging (contract `docs/staging_contract.md`, confirmed by Sama (S3) on 22 Nov 2026): `stg_property`, `stg_agent`, `stg_viewing`, `map_property`, `map_agent`, `excluded_columns`, `etl_step_log`, `dq_checks`
- Gold: `fact_viewing`, `dim_property`, `dim_agent`, `dim_office`, `dim_date` (owner: Sama, S3), see `docs/star_schema.md`; layer counts in `databricks/05_layer_counts.sql`
- Job: `sama_sync_now`, tasks `bronze` → `staging` → `gold`, about 4 minutes per run (reference run of 23 Nov 2026: 3 min 56 s, see `docs/sync_now.md`) (owner: Sama, S3)

**How to run it**
1. Run `databricks/00_setup_catalog.sql` once in the SQL Editor.
2. Import and run `databricks/02_extract_bronze.py` (bronze), `databricks/02_staging.py` (staging) and `databricks/03_gold_star.sql` (gold), or run the whole job `sama_sync_now`.
3. Or press **Sync now** on the dashboard's Warehouse page, which triggers the Databricks job through the Jobs API (`docs/sync_now.md`).

**Owner**
Ahmed (S2): bronze and staging · Sama (S3): gold, job and Sync now

**Bronze and staging facts (S2)**
- Supabase password: Databricks secret scope `real_estate`, key `supabase_password`, read with `dbutils.secrets.get` (names only; the value is not in the repo)
- Bronze: 159 rows, Supabase = bronze on 8/8 tables
- Staging: `stg_property` 30, `stg_agent` 26, `stg_viewing` 57, `map_property` 36, `map_agent` 30, `excluded_columns` 16
- Notebooks in the workspace: `/Users/it8417.group4@gmail.com/02_extract_bronze` and `/Users/it8417.group4@gmail.com/02_staging`

---

## MongoDB Atlas

**What it holds**
Buyer interest data that suits documents: each property with embedded buyer comments and a favourites counter, plus inspection reports with embedded findings.

**How the tutor gets in**
Sign in at https://cloud.mongodb.com with the group account, open cluster `realestatedb` → Browse Collections → database `real_estate`.

**Named objects**
- Database `real_estate`
- Collection `property_interest` (`_id` = PostgreSQL `property_id`, `address`, `price`, `buyer_comments[]`, `favorites`); index `favorites_desc_id_asc`
- Collection `inspection_reports` (`property_id` → `property_interest._id`, `findings[]`); index `property_id_1`
- Design: `docs/mongo_model.md`

**How to run it**
Run the numbered scripts in `mongodb/`, starting with `python mongodb/01_import.py` (idempotent upsert from Supabase that keeps existing comments and favourites). See each script's header for what it does.

**Owner**
Mohammed Mahmood (S4)

**Status — Completed**
- Network Access: Configured according to the team's 17 November decision for Streamlit Cloud connectivity.
- Buyer Interest Dashboard: Implemented in `app/pages/4_Buyer_Interest.py`, with MongoDB comments, ratings, and favorites.
- MongoDB scripts: Duplicate files removed and `03_add_favorite.py` renamed to `08_add_favorite.py`. Changes documented in `docs/decisions.md`.

---

## Streamlit dashboard

**What it holds**
The integration front end in `app/`. Every page reads its secrets from Streamlit secrets only and never displays them.

| Page | File | What it shows | Owner |
|---|---|---|---|
| Home | `app/Home.py` | Live health check of all four databases (status, row count, response time) | Mohammed Sami (S5) |
| Operational | `app/pages/1_Operational.py` | Both operational schemas live from Supabase with a two-schema comparison toggle, the `v_listing_activity` view, and an add-a-viewing form | Ammar (S1) |
| Data Quality | `app/pages/2_Data_Quality.py` | ETL logs from Databricks: rows in/out per step, excluded columns, DQ tests | Ahmed (S2) |
| Warehouse | `app/pages/3_Warehouse.py` | **Sync now** button with before/after row counts, and a viewings-by-office chart with an office filter | Sama (S3) |
| Buyer Interest | `app/pages/4_Buyer_Interest.py` | MongoDB favourites, buyer comments, ratings and comment submission | Mohammed Mahmood (S4) |
| Semantic Search | `app/pages/5_Semantic_Search.py` | Search by meaning with price and agent from `agency_listings` | Mohammed Sami (S5) |

**How the tutor gets in**
The app is private (decision in `docs/decisions.md`, 24 Nov 2026), so it needs a Streamlit sign-in:
1. Open https://it8417-real-estate-aeur5nczrkxyow4fs4wxs7.streamlit.app. Streamlit shows its sign-in page instead of the app.
2. Sign in to Streamlit Community Cloud with the group account `it8417.group4@gmail.com`.
3. The app opens on **Home**. The other five pages are in the sidebar.

If the app has been idle for 12 hours, Streamlit shows that it has gone to sleep: press the button to wake it and wait about a minute. On Home, the Databricks check can take up to a minute while the SQL warehouse starts.

**Named objects**
- Secret key names: `.streamlit/secrets.toml.example` (`SUPABASE_POOLER_URL`, `MONGODB_URI`, `[databricks]` `host`, `http_path`, `warehouse_id`, `token`, `job_id`)
- Dependencies: `requirements.txt` (Python 3.12 or newer; CPU-only PyTorch on Linux)

**How to run it**
See [Running locally](#running-locally).

**Owner**
Mohammed Sami (S5), with each page owned by the student listed above.

**Status**
- All secret keys, including `[databricks]` with the `job_id` of `sama_sync_now`, are set in the Cloud app settings (24 Nov 2026).
- Cloud check on 24 Nov 2026, signed in as the group account: Home shows four green checks and all six app files load.

---

## GitHub

**What it holds**
All code, SQL, notebook sources and design documents. No secrets.

**How the tutor gets in**
The repository is private. Sign in to https://github.com with the group account (it owns the organisation `it8417-group4`) and open https://github.com/it8417-group4/it8417-real-estate. Commit history shows each student's own work; GitHub usernames are in [Team and ownership](#team-and-ownership).

**Named objects**
- Repository `it8417-group4/it8417-real-estate`, default branch `main`
- `.gitignore` excludes `.env`, `.env.*` and `.streamlit/secrets.toml`

**How to run it**
`git clone https://github.com/it8417-group4/it8417-real-estate.git`, then follow [Running locally](#running-locally).

**Owner**
Mohammed Sami (S5)

**Status**
- Visibility: private, owned by the group account's organisation.
- Commits per student: `git shortlog -sn --no-merges main`.
- The submission commit will be tagged in Week 5.

---

## Repo layout

```
.devcontainer/  dev container for GitHub Codespaces (S5)
.streamlit/   secrets.toml.example: secret key names only (S5)
app/          Streamlit dashboard: Home.py (S5), pages/ (one page per owner, see table above)
databricks/   catalog setup, bronze/staging notebooks (S2), Sync now job and gold (S3)
docs/         design docs, decisions, report notes and screenshots (each file by its owner)
etl/          extraction spike (S2)
mongodb/      MongoDB import, extensions, CRUD, aggregations, indexes (S4)
sql/          operational schemas, seed data and verification (S1)
vector/       pgvector embedding, semantic search module and spikes (S5)
requirements.txt  Python packages for the dashboard (S5)
```

## Team and ownership

Each student commits from their own GitHub account, so the commit history shows who built what.

| Student | GitHub | Role | Folders / files | Dashboard page(s) |
|---|---|---|---|---|
| Ammar (S1) | `3mmarz` | Operational database (Supabase PostgreSQL), report editor | `sql/`, `app/pages/1_Operational.py`, `docs/schema_design.md`, `docs/erd_operational_v0.png`, `docs/generate_operational_erd.py`, `docs/pipeline_flows_v0.md`, `docs/report_outline.md`, `docs/task3_*` | Operational |
| Ahmed (S2) | `Ahmed-bh04` | ETL: extraction, bronze and staging | `databricks/01_pull_spike.py`, `databricks/02_*`, `etl/`, `app/pages/2_Data_Quality.py`, `docs/data_path.md`, `docs/staging_contract.md` | Data Quality |
| Sama (S3) | `samanassar30-collab` | Gold star schema, Databricks job, Sync now | `databricks/03_gold_star.sql`, `databricks/job_sync_now.json`, `databricks/04_analytical_queries.sql`, `databricks/05_layer_counts.sql`, `app/pages/3_Warehouse.py`, `docs/star_schema.md`, `docs/erd_warehouse.png`, `docs/sync_now.md` | Warehouse |
| Mohammed Mahmood (S4) | `mohd22731` | MongoDB Atlas, project coordination | `mongodb/`, `app/pages/4_Buyer_Interest.py`, `docs/mongo_model.md`, `docs/decisions.md`, `docs/keep_awake.md`, `docs/week1_coordination.md` | Buyer Interest |
| Mohammed Sami (S5) | `NotHemo` | pgvector, Streamlit deployment, README and GitHub | `vector/`, `app/Home.py`, `app/pages/5_Semantic_Search.py`, `.streamlit/secrets.toml.example`, `.devcontainer/`, `.gitignore`, `requirements.txt`, `README.md`, `docs/embedding_decision.md` | Home, Semantic Search |

Each student's report notes and screenshots are in `docs/report_notes/` (`S1_ammar.md` … `S5_sami.md`, images in `img/`). `docs/decisions.md` is the team's decision log (kept by Mohammed Mahmood, S4); each student adds their own rows.

## Running locally

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .streamlit\secrets.toml.example .streamlit\secrets.toml   # macOS/Linux: cp
# fill in .streamlit/secrets.toml from the group vault (the file is git-ignored)
streamlit run app/Home.py
```

Some command-line scripts in `mongodb/` and `etl/` read their values from a git-ignored `.env` instead; see each script's header.

## Team rules

- Commit only in your own folders, from your own GitHub account.
- Run `git pull --rebase` before every push.
- No secrets in the repository: no passwords, tokens, keys or connection strings in code, docs or commit messages.
- Never rewrite or force-push history.
