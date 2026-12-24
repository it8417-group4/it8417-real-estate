<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/banner_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/readme/banner_light.png">
  <img src="docs/readme/banner_dark.png" alt="IT8417 Group 4, Real estate listings: Find the right home. Run both offices well. Two offices, four databases: Supabase PostgreSQL, Databricks, MongoDB Atlas and pgvector. A lit home has had an offer.">
</picture>

# IT8417 Real Estate Listings (Group 4)

Two real estate offices, an agency and a franchise, keep their own listings, agents and viewings, with duplicates and dirty data between them (brief, Appendix H). We bring them together across four databases and show the result in one Streamlit dashboard. Each section below opens with the question it answers.

<p align="center">
  <img src="docs/readme/page_home.png" width="100%" alt="Home page of the dashboard: a street with one building per home, taller for a higher price, with the lights on in the homes that have had an offer">
  <br>
  <sub><b>REAL ESTATE DASHBOARD · HOME</b> on the cloud URL in Dark mode (23 Dec 2026)</sub>
</p>

## Quick links

- **Live dashboard:** https://it8417-real-estate-aeur5nczrkxyow4fs4wxs7.streamlit.app (private: sign in first, see [below](#signing-in-to-the-dashboard))
- **Repository:** https://github.com/it8417-group4/it8417-real-estate
- **Group account:** `it8417.group4@gmail.com` opens every platform. The tutor gets the password in a separate private file, `Group4_Access.txt`. It is **not** in this repository or in the report.

## Contents

1. [Where to look (for the marker)](#where-to-look-for-the-marker)
2. [How the pieces connect](#how-the-pieces-connect)
3. [Supabase PostgreSQL](#supabase-postgresql)
4. [pgvector](#pgvector)
5. [Databricks](#databricks)
6. [MongoDB Atlas](#mongodb-atlas)
7. [Streamlit dashboard](#streamlit-dashboard)
8. [GitHub](#github)
9. [Running locally](#running-locally)
10. [Repo layout](#repo-layout)
11. [Team and ownership](#team-and-ownership)
12. [Team rules](#team-rules)

---

## Where to look (for the marker)

<sub><b>FOR THE MARKER</b></sub>

**Where is each piece, and how do I get in?**

Sign in to each platform with the group account, then open:

| Platform | Sign in at | Sign in with | Open |
|---|---|---|---|
| Supabase | https://supabase.com/dashboard | E-mail and password | Project ref `wydljapyvksttaylmzfj` (region `eu-north-1`) → Table Editor or SQL Editor |
| pgvector | Same Supabase project | Already signed in | Schema `vector_store`, table `property_embeddings`; the search runs on the dashboard's **Semantic Search** page |
| Databricks | https://dbc-4dcc7087-092e.cloud.databricks.com | **Continue with Google** | Catalog Explorer → catalog `real_estate`, or the SQL Editor on "Serverless Starter Warehouse" |
| MongoDB Atlas | https://cloud.mongodb.com | **Google** | Project 0 → cluster `RealEstateDB` → **Browse collections** → database `real_estate` |
| Streamlit | The live dashboard URL above | **Continue with Google** | Opens on **Home**; the other five pages are in the sidebar |
| GitHub | https://github.com | User `it8417-group4` and password | Repository `it8417-group4/it8417-real-estate` (owned by the group account) |

If a platform asks for a code, look in the group's mailbox: open https://mail.google.com with the same account. MongoDB Atlas always sends its code there on a new device.

The dashboard and the repository are private. Without a sign-in, Streamlit shows "You do not have access to this app or it does not exist" and GitHub shows a 404 page. Both open after you sign in with the group account.

**If a platform is asleep.** Everything runs on free plans, which stop when nobody uses them. No data is lost.

| Platform | What you see | What to do |
|---|---|---|
| Supabase | The project is paused (free projects pause after about a week without use), so the Operational and Semantic Search pages can't load | Open the project on https://supabase.com/dashboard and press **Resume project**. It is ready after a few minutes. Then press **Check again** in the dashboard's sidebar |
| Streamlit | The app is asleep (after 12 hours without visitors) | Press the button to wake it and wait about a minute |
| Databricks | The first query or the first page is slow | Wait up to a minute while the SQL warehouse starts. The Free Edition also has a daily compute limit: if the warehouse refuses to start, try again later |

---

## How the pieces connect

<sub><b>SEVEN FLOWS</b></sub>

**How does data move between the four databases?**

The brief defines seven data flows. Arrow numbers match the flow numbers; the full diagram with every named object and the dated evidence for each run is in [`docs/pipeline_flows.md`](docs/pipeline_flows.md).

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryColor': '#191C24', 'primaryTextColor': '#E8EAF0', 'primaryBorderColor': '#2C2F3E', 'lineColor': '#8F94A3', 'clusterBkg': '#0F1015', 'clusterBorder': '#2C2F3E', 'titleColor': '#F06AA6', 'edgeLabelBackground': '#262A3B', 'tertiaryTextColor': '#E8EAF0', 'textColor': '#E8EAF0'}}}%%
flowchart LR
    subgraph SUPA["Supabase PostgreSQL"]
        AL["agency_listings"]
        FO["franchise_office"]
        PIS["property_interest_summary"]
        PE["vector_store.property_embeddings<br/>all-MiniLM-L6-v2 · 384 dims"]
    end
    subgraph DBX["Databricks · real_estate"]
        BR["bronze"] --> STG["staging"] --> GLD["gold star schema"]
    end
    subgraph MON["MongoDB Atlas · real_estate"]
        M3[["comment, favourite and<br/>inspection scripts"]]
        PI["property_interest"]
        IR["inspection_reports"]
    end
    APP["Streamlit dashboard"]

    AL -->|1| BR
    FO -->|1| BR
    AL -->|2| PI
    M3 -->|3| PI
    M3 -->|3| IR
    PI -->|4| PIS
    AL -->|5| PE
    PE -->|6| AL
    SUPA -->|7| APP
    DBX -->|7| APP
    MON -->|7| APP
    APP -->|Sync now| BR
    classDef app fill:#D92674,stroke:#D92674,color:#FFFFFF
    class APP app
```

| Flow | What happens | Script or notebook |
|---|---|---|
| 1 | Both Supabase schemas are pulled into Databricks and cleaned into the star schema | `databricks/02_extract_bronze.py`, `02_staging.py`, `03_gold_star.sql`; job `sama_sync_now` |
| 2 | Agency properties are imported into MongoDB with `_id` = `property_id` | `mongodb/01_import.py` |
| 3 | Buyer comments, favourites and inspection reports are added in MongoDB | `mongodb/02_extend.py`, `03_inspection_reports.py`, `08_add_favorite.py`, Buyer Interest page |
| 4 | MongoDB totals per property are written back to Supabase | `mongodb/07_sync_back.py` → `agency_listings.property_interest_summary` |
| 5 | Property descriptions are embedded into pgvector | `vector/01_embed_properties.py` |
| 6 | A search finds the closest descriptions and joins back price and agent | `vector/semantic_search.py`, `vector/02_search.py` |
| 7 | The dashboard reads all four databases | `app/` |

---

## Supabase PostgreSQL

<sub><b>OPERATIONAL SOURCE</b> · Ammar (S1)</sub>

**What do the two offices have on record?**

**What it holds.** The operational source data of the two offices. `agency_listings` is normalised; `franchise_office` describes the same business with other names and keys and is deliberately less normalised. Duplicates across the schemas and dirty data give the ETL something to clean.

<p align="center">
  <img src="docs/readme/page_operational.png" width="100%" alt="Operational page: the same home as each office stores it, side by side, read live from both schemas">
  <br>
  <sub><b>FOR OFFICE MANAGERS · OPERATIONAL POSTGRESQL</b>: both schemas live from Supabase (23 Dec 2026)</sub>
</p>

<p align="center">
  <img src="docs/erd_agency_listings.png" width="49%" alt="Entity relationship diagram of the agency_listings schema: agent, property, listing and viewing">
  <img src="docs/erd_franchise_office.png" width="49%" alt="Entity relationship diagram of the franchise_office schema: realtor, unit, prospect and showing">
  <br>
  <sub>Operational ERD (Figure 23): <code>agency_listings</code> and <code>franchise_office</code>.</sub>
</p>

<details>
<summary><b>Named objects</b></summary>

- Schema `agency_listings`: `agent`, `property`, `listing`, `viewing`, plus the Flow 4 target `property_interest_summary` (written by the MongoDB sync-back, not a source table)
- Views: `agency_listings.v_listing_activity` and `agency_listings.v_monthly_viewing_comparison` (both `security_invoker`)
- Schema `franchise_office`: `realtor`, `unit`, `prospect`, `showing`
- Connection used by Databricks, the dashboard and the scripts: the **session pooler** (IPv4); see `docs/data_path.md`
- Not part of the design: schema `s2_scratch` (one table, 5 rows) is left over from the first connection test in Week 1
- Design and ERD: `docs/schema_design.md`, `docs/erd_operational_v0.png` (both schemas), `docs/erd_agency_listings.png` and `docs/erd_franchise_office.png` (one each, larger text)

</details>

**How to run it.** Run the scripts in `sql/` in the Supabase SQL Editor, in this order. 01, 02 and 03 are non-destructive and safe to re-run.

| Script | What it does |
|---|---|
| `01_agency_listings.sql`, `02_franchise_office.sql` | Schemas and the Week 1 seed |
| `03_seed_expand.sql` | Week 2 seed, up to 159 rows |
| `03_verify_operational.sql` | Read-only checks and per-table counts |
| `04_crud_agency.sql`, `05_crud_franchise.sql` | CRUD demos that roll back |
| `06_views.sql` | The two views |
| `07_sync_back_target.sql` | Flow 4 target table |

Verifier from a terminal (every non-empty `passed` value must be `t`):

```bash
psql "<SUPABASE_POOLER_URL>" -f sql/03_verify_operational.sql
```

**Row counts.** 159 rows in the 8 source tables on 24 Nov 2026 (agent 15, property 18, listing 18, viewing 30; realtor 15, unit 18, prospect 15, showing 30), plus 18 in `property_interest_summary`. Counted with `sql/03_verify_operational.sql` (99/99 checks passed); details in `docs/schema_design.md`, sections 6 and 8. The live table `viewing` holds 33 rows, because three test viewings were added with the dashboard form after the reference run of 23 Nov 2026.

**Owner.** Ammar (S1)

---

## pgvector

<sub><b>SEMANTIC SEARCH</b> · Mohammed Sami (S5)</sub>

**Which homes match what a buyer describes?**

**What it holds.** One 384-dimension embedding per property description, made locally with `all-MiniLM-L6-v2` (sentence-transformers) and L2-normalised. The dashboard uses it to search properties by meaning, then joins back the price and agent from `agency_listings`.

<p align="center">
  <img src="docs/readme/page_semantic_search.png" width="100%" alt="Semantic Search page: search box, three example searches and the ranked homes with a match bar">
  <br>
  <sub><b>FOR BUYERS · SEMANTIC SEARCH</b>: describe a home in your own words or press an example (23 Dec 2026)</sub>
</p>

<p align="center">
  <img src="docs/report_notes/img/S5_2026-12-05_fig14_cli_search.png" width="900" alt="Command-line search results for 3-bedroom near the beach with a garden">
  <br>
  <sub>Command-line search for "3-bedroom near the beach with a garden": top 5 with similarity, price and agent (5 Dec 2026).</sub>
</p>

<details>
<summary><b>Named objects</b></summary>

- Extension `vector`, installed in schema `extensions`
- Table `vector_store.property_embeddings` (`property_id` → `agency_listings.property`, `description`, `description_hash`, `embedding vector(384)`, `model`, `embedded_at`)
- Index `property_embeddings_embedding_hnsw_idx` (HNSW, `vector_cosine_ops`, matching the `<=>` cosine distance used by the search)
- Search module `vector/semantic_search.py`: one SQL statement takes the nearest k by cosine distance, then the property, its most recent listing and that listing's agent
- Decisions: the model in `docs/embedding_decision.md`; the HNSW index in `docs/decisions.md` (24 Nov 2026); the switch to MiniLM in `docs/decisions.md` (2 Dec 2026)

</details>

**How to run it.** Both scripts read `SUPABASE_POOLER_URL` from `.streamlit/secrets.toml`. No embedding API or key is used. The first run downloads the model weights (about 90 MB) from Hugging Face.

| Task | Command |
|---|---|
| Embed new or changed descriptions (re-runnable: rows with the same text and model are skipped) | `python vector/01_embed_properties.py` |
| After a change of model or dimension: replace every stored vector and rebuild the index (deletes the old vectors) | `python vector/01_embed_properties.py --rebuild` |
| Search from the command line | `python vector/02_search.py "3-bedroom near the beach with a garden"` |

Check in the SQL Editor (expected: 18 rows, 384 dimensions, norm 1.0):

```sql
SELECT count(*), min(vector_dims(embedding)),
       round(min(vector_norm(embedding))::numeric, 4), round(max(vector_norm(embedding))::numeric, 4)
FROM vector_store.property_embeddings;
```

**Status**
- 18 of 18 `agency_listings.property` descriptions embedded with all-MiniLM-L6-v2 (2 Dec 2026).
- Embeddings are refreshed by running `01_embed_properties.py`; Sync now does not re-embed. Run it after any description is added or changed.
- Known limitation: an embedding is kept if its property's description later becomes NULL.

**Owner.** Mohammed Sami (S5)

---

## Databricks

<sub><b>WAREHOUSE</b> · Ahmed (S2), Sama (S3)</sub>

**Can we trust the numbers, and how are viewings going?**

**What it holds.** The warehouse: a raw copy of both Supabase schemas (bronze), typed, cleansed and de-duplicated data (staging), and a star schema for analysis (gold).

<table>
  <tr>
    <td width="50%"><img src="docs/readme/page_warehouse.png" alt="Warehouse page: the key figures, Sync now with the row counts, and the two offices from viewing to offer"></td>
    <td width="50%"><img src="docs/readme/page_data_quality.png" alt="Data Quality page: the latest run and tests, and home 1006 in the bronze layer"></td>
  </tr>
  <tr>
    <td><sub><b>FOR OFFICE MANAGERS · WAREHOUSE</b>: Sync now and how viewings are going</sub></td>
    <td><sub><b>ADMIN · DATA QUALITY</b>: can we trust the numbers?</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/report_notes/img/S3_2026-12-25_fig22a_job_tasks.png" width="700" alt="Databricks job sama_sync_now with tasks bronze, staging and gold succeeded">
  <br>
  <sub>Job <code>sama_sync_now</code>: bronze → staging → gold, all three tasks succeeded (Figure 22).</sub>
</p>

<details>
<summary><b>Gold star schema (ERD)</b></summary>
<p align="center">
  <img src="docs/erd_warehouse.png" width="700" alt="Star schema with fact_viewing and four dimensions">
</p>
</details>

<details>
<summary><b>Named objects</b></summary>

- Catalog `real_estate` with schemas `bronze`, `staging`, `gold` (`databricks/00_setup_catalog.sql`)
- Bronze: `bronze.<schema>__<table>` for all 8 source tables, e.g. `bronze.agency_listings__property`, `bronze.franchise_office__unit`; load log `bronze.etl_load_log`
- Staging (contract `docs/staging_contract.md`, confirmed by Sama (S3) on 22 Nov 2026): `stg_property`, `stg_agent`, `stg_viewing`, `map_property`, `map_agent`, `excluded_columns`, `etl_step_log`, `dq_checks`
- Gold: `fact_viewing`, `dim_property`, `dim_agent`, `dim_office`, `dim_date` (owner: Sama, S3), see `docs/star_schema.md`; layer counts in `databricks/05_layer_counts.sql`
- Job `sama_sync_now`, tasks `bronze` → `staging` → `gold`, two to four minutes per run (reference run of 23 Nov 2026: 3 min 56 s; runs of 23 to 25 Dec 2026: 132 to 182 s, see `docs/sync_now.md`). Since 1 Dec 2026 each task gets the parameter `run_id`, so the ETL logs carry the same run ID that the dashboard's Sync now button receives.
- Supabase password: Databricks secret scope `real_estate`, key `supabase_password`, read with `dbutils.secrets.get` (names only; the value is not in the repo)
- Notebooks in the workspace: `/Users/it8417.group4@gmail.com/02_extract_bronze`, `/Users/it8417.group4@gmail.com/02_staging` and `/Users/it8417.group4@gmail.com/03_gold_star`
- Not part of the design: `bronze.test_property` (5 rows) and the notebook `01_pull_spike` are left over from the first connection test in Week 1

</details>

**How to run it**
1. Run `databricks/00_setup_catalog.sql` once in the SQL Editor.
2. Import and run `databricks/02_extract_bronze.py` (bronze), `databricks/02_staging.py` (staging) and `databricks/03_gold_star.sql` (gold), or run the whole job `sama_sync_now`.
3. Or press **Sync now** on the dashboard's Warehouse page, which triggers the job through the Jobs API (`docs/sync_now.md`).

**Row counts (S2).** Bronze 159 rows, Supabase = bronze on 8/8 tables. Staging: `stg_property` 30, `stg_agent` 26, `stg_viewing` 57, `map_property` 36, `map_agent` 30, `excluded_columns` 16. These are the counts of the reference run (23 Nov 2026), which the report uses. With the three test viewings, the live counts are 162 in bronze and 60 in `stg_viewing` and `fact_viewing` (24 Dec 2026).

**Owners.** Ahmed (S2): bronze and staging · Sama (S3): gold, job and Sync now

---

## MongoDB Atlas

<sub><b>BUYER INTEREST</b> · Mohammed Mahmood (S4)</sub>

**Which homes do buyers love?**

<p align="center">
  <img src="docs/readme/page_buyer_interest.png" width="100%" alt="Buyer Interest page: favourites, comments, average rating and the homes buyers talk about">
  <br>
  <sub><b>FOR BUYERS · BUYER INTEREST</b>: favourites, comments and ratings from MongoDB (25 Dec 2026)</sub>
</p>

**What it holds.** Buyer interest data that suits documents: each property with its embedded buyer comments and a favourites counter, plus inspection reports with embedded findings.

<details>
<summary><b>Named objects</b></summary>

- Database `real_estate`
- Collection `property_interest` (`_id` = PostgreSQL `property_id`, `address`, `price`, `buyer_comments[]`, `favorites`); index `favorites_desc_id_asc`, used by "Which homes have the most favourites?"
- Collection `inspection_reports` (`property_id` → `property_interest._id`, `findings[]`); index `property_id_1`, used by "What do the inspection reports say?"
- Not part of the design: the collection `property_test` (one document) is left over from the first connection test in Week 1
- Design: `docs/mongo_model.md`

</details>

**How to run it.** Run the numbered scripts in `mongodb/`, starting with `python mongodb/01_import.py` (an idempotent upsert from Supabase that keeps existing comments and favourites). Each script's header says what it does.

**Status**
- Network Access is set according to the team's 17 Nov decision, so Streamlit Cloud can connect (database authentication is still required).
- Buyer Interest page: `app/pages/4_Buyer_Interest.py`, with MongoDB comments, ratings, favourites and inspection reports. Its two indexed queries are in `app/interest_queries.py`.
- Script clean-up: duplicate files removed and `03_add_favorite.py` renamed to `08_add_favorite.py`; logged in `docs/decisions.md`.

**Owner.** Mohammed Mahmood (S4)

---

## Streamlit dashboard

<sub><b>DASHBOARD</b> · Mohammed Sami (S5), design Ahmed (S2)</sub>

**One page per question: who is it for, and what does it answer?**

**What it holds.** The integration front end in `app/`. Every page reads its secrets from Streamlit secrets only and never displays them.

Each page title asks the question the page answers. The sidebar shows each page's database in brackets and, on every page, whether the four databases are awake. The pages also tell one story: they follow home 1006, one home of our sample data, from the street to the search (see [docs/design.md](docs/design.md)). The **Story mode** switch in the sidebar turns the story on for a presentation and off for normal use.

| Page (database) | File | Who it is for and what it shows | Owner |
|---|---|---|---|
| Home (all four) | `app/Home.py` | Every home drawn as a street (height = asking price, lights on = has had an offer), the key figures, a schematic map of the price per m² by area, price against area, and, with Story mode on, the stops of the story of home 1006 | Mohammed Sami (S5) |
| Operational (Supabase PostgreSQL) | `app/pages/1_Operational.py` | Office managers: home 1006 as each office stores it, the most-viewed listings from `v_listing_activity` with an add-a-viewing form, and both schemas live with a comparison toggle | Ammar (S1) |
| Data Quality (Databricks) | `app/pages/2_Data_Quality.py` | Admin: the last run and the tests passed, home 1006 followed through Bronze, Staging and Gold with a layer switch, where the ETL takes rows out, bronze against Supabase, excluded columns, rows in and out per step | Ahmed (S2) |
| Warehouse (Databricks) | `app/pages/3_Warehouse.py` | Office managers: the key figures, **Sync now** with row counts before and after, viewings to offers per office, homes to follow up, viewings per week with an office filter, viewings by weekday and month, offer rate, agent conversion, offers against asking price, price per m² by type | Sama (S3) |
| Buyer Interest (MongoDB) | `app/pages/4_Buyer_Interest.py` | Buyers: favourites, comments and ratings per home, the most favourited homes, then one home with its PostgreSQL facts, its MongoDB comments, the comment form beside them and its inspection reports | Mohammed Mahmood (S4) |
| Semantic Search (pgvector) | `app/pages/5_Semantic_Search.py` | Buyers: describe a home in your own words (or press an example), get ranked matches with a similarity score, price and agent from `agency_listings` | Mohammed Sami (S5) |

The look ("Lights on": dusk colours, amber for the one thing to look at, with a Light/Dark toggle at the top of the sidebar) comes from `.streamlit/config.toml`, `app/ui.py` and `app/visuals.py`, by Ahmed (S2). Page owners keep their page logic and queries.

Screenshots of every page are in the database sections above, all taken on the cloud URL in Dark mode on 23 and 25 Dec 2026.

### Signing in to the dashboard

The app is private (decision in `docs/decisions.md`, 24 Nov 2026):

1. Open https://it8417-real-estate-aeur5nczrkxyow4fs4wxs7.streamlit.app. Streamlit shows "You do not have access to this app or it does not exist", because you are not signed in yet.
2. Press **sign in** on that page, then **Continue with Google**, and use the group account `it8417.group4@gmail.com`. If you are signed in with another account, sign out first.
3. The app opens on **Home** in Dark mode. Always use this address: the page "Your apps" on share.streamlit.io can be empty for an invited viewer. The other five pages are in the sidebar, and the **Light** button at the top of the sidebar switches the theme.

If the app has been idle for 12 hours, Streamlit shows that it is asleep: press the button to wake it and wait about a minute. In the sidebar, the Databricks check can take up to a minute while the SQL warehouse starts.

<details>
<summary><b>Named objects</b></summary>

- Secret key names: `.streamlit/secrets.toml.example` (`SUPABASE_POOLER_URL`, `MONGODB_URI`, `[databricks]` `host`, `http_path`, `warehouse_id`, `token`, `job_id`)
- Dependencies: `requirements.txt` (Python 3.12 or newer; CPU-only PyTorch on Linux). Streamlit Cloud runs Python 3.13.
- Design ("Lights on"), contrast checks and chart plan: `docs/design.md`; theme in `.streamlit/config.toml`; shared look in `app/ui.py`, drawings in `app/visuals.py`. The earlier design is kept under the tag `design-corona`.

</details>

**Status**
- All secret keys, including `[databricks]` with the `job_id` of `sama_sync_now`, are set in the Cloud app settings (24 Nov 2026).
- The group account was invited to the private app on 24 Nov 2026 and opened it from a clean private window on 24 Nov and 5 Dec 2026 (`docs/decisions.md`).
- Semantic Search on the cloud URL returns results with the local MiniLM model (2 Dec 2026).
- New page structure (23 Dec 2026): all six pages load on the cloud URL, the database status in the sidebar shows all four awake, and Sync now carried a test viewing into the warehouse in 144 seconds. The Story mode switch was tested on and off on every page.

**Owner.** Mohammed Sami (S5), with each page owned by the student listed above.

---

## GitHub

<sub><b>CODE</b> · Mohammed Sami (S5)</sub>

**Who built what?**

**What it holds.** All code, SQL, notebook sources and design documents. No secrets.

**How the tutor gets in.** The repository is private, so GitHub shows a 404 page until you sign in. Sign in to https://github.com with the group account (GitHub user `it8417-group4`, the owner of the repository) and open https://github.com/it8417-group4/it8417-real-estate. The commit history shows each student's own work; GitHub usernames are in [Team and ownership](#team-and-ownership).

- Default branch `main` holds the submitted version.
- `.gitignore` excludes `.env`, `.env.*` and `.streamlit/secrets.toml`.
- Commits per student: `git shortlog -sn --no-merges main`.

**Owner.** Mohammed Sami (S5)

---

## Running locally

The tutor doesn't need this section, because the live dashboard already runs. A local run needs the team's own keys. Python 3.12 or newer is required.

```bash
git clone https://github.com/it8417-group4/it8417-real-estate.git
cd it8417-real-estate
python -m venv .venv
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .streamlit\secrets.toml.example .streamlit\secrets.toml   # macOS/Linux: cp
# fill in .streamlit/secrets.toml from the group vault (the file is git-ignored)
streamlit run app/Home.py
```

The command-line scripts in `mongodb/` and `etl/` read their values from a git-ignored `.env` instead (copy `.env.example`); `mongodb/07_sync_back.py` and `vector/` use `.streamlit/secrets.toml`.

---

## Repo layout

```
.devcontainer/     dev container for GitHub Codespaces (S5)
.streamlit/        config.toml (theme) and secrets.toml.example: secret key names only (S5)
app/               Streamlit dashboard: Home.py (S5), ui.py and visuals.py (shared look), interest_queries.py (S4), pages/ (one page per owner)
databricks/        catalog setup, bronze/staging notebooks (S2), Sync now job and gold (S3)
docs/              design docs, decisions, report notes and screenshots (each file by its owner)
etl/               extraction spike (S2)
mongodb/           MongoDB import, extensions, CRUD, aggregations, indexes (S4)
sql/               operational schemas, seed data and verification (S1)
vector/            pgvector embedding, semantic search module and Week 1 spikes (S5)
.env.example       names of the values the mongodb/ and etl/ scripts read (S4)
requirements.txt   Python packages for the dashboard (S5)
```

## Team and ownership

Each student commits from their own GitHub account, so the commit history shows who built what. On 22 December 2026 the team agreed that Ahmed (S2) would finish the remaining work in every area. Those commits are in Ahmed's name, and the message names the area's owner where the area belongs to another member.

| Student | GitHub | Role | Folders / files | Dashboard page |
|---|---|---|---|---|
| Ammar (S1) | `3mmarz` | Operational database (Supabase PostgreSQL), report editor | `sql/`, `app/pages/1_Operational.py`, `docs/schema_design.md`, `docs/erd_operational_v0.png`, `docs/generate_operational_erd.py`, `docs/pipeline_flows.md`, `docs/report_outline.md`, `docs/task3_*` | Operational |
| Ahmed (S2) | `Ahmed-bh04` | ETL: extraction, bronze and staging; dashboard design | `databricks/01_pull_spike.py`, `databricks/02_*`, `etl/`, `app/pages/2_Data_Quality.py`, `docs/data_path.md`, `docs/staging_contract.md`, `docs/design.md` | Data Quality |
| Sama (S3) | `samanassar30-collab` | Gold star schema, Databricks job, Sync now | `databricks/03_gold_star.sql`, `databricks/job_sync_now.json`, `databricks/04_analytical_queries.sql`, `databricks/05_layer_counts.sql`, `app/pages/3_Warehouse.py`, `docs/star_schema.md`, `docs/erd_warehouse.png`, `docs/sync_now.md` | Warehouse |
| Mohammed Mahmood (S4) | `mohd22731` | MongoDB Atlas, project coordination | `mongodb/`, `app/pages/4_Buyer_Interest.py`, `docs/mongo_model.md`, `docs/decisions.md`, `docs/keep_awake.md`, `docs/week1_coordination.md` | Buyer Interest |
| Mohammed Sami (S5) | `NotHemo` | pgvector, Streamlit deployment, README and GitHub | `vector/`, `app/Home.py`, `app/pages/5_Semantic_Search.py`, `.streamlit/secrets.toml.example`, `.devcontainer/`, `.gitignore`, `requirements.txt`, `README.md`, `docs/embedding_decision.md` | Home, Semantic Search |

Each student's report notes and screenshots are in `docs/report_notes/` (`S1_ammar.md` … `S5_sami.md`, images in `img/`). `docs/decisions.md` is the team's decision log, kept by Mohammed Mahmood (S4); each student adds their own rows.

## Team rules

- Commit only in your own folders, from your own GitHub account.
- Run `git pull --rebase` before every push.
- No secrets in the repository: no passwords, tokens, keys or connection strings in code, docs or commit messages.
- Never rewrite or force-push history.
