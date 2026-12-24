# Report notes: Mohammed Sami (S5), pgvector + platform

Raw material for report sections 2.4 (pgvector), 6.1 (dashboard overview + Home), 6.6 (Semantic Search) and Appendices A and B. Weeks 1–3.

**Week 4 change:** the embedding model is now the local all-MiniLM-L6-v2 (384 dimensions). Sections 2, 4, 5 and 6 below describe the Weeks 1–3 Gemini setup; section 12 has what is true now.

## 1. What I built

| When | What | Files | Commits |
|---|---|---|---|
| Week 1, 28 Oct – 4 Nov | Repo layout and `.gitignore`; embedding spike comparing Gemini and MiniLM, then the same test in scratch pgvector tables; embedding decision; first Home check (Supabase only) | `vector/spike_local.py`, `vector/spike.py`, `vector/descriptions.json`, `docs/embedding_decision.md`, `app/Home.py` | `373b164`, `f89644a`, `9188c75`, `b27126a`, `3795c22`, `5029f26`, `887b04c` |
| Week 2, 17–18 Nov | Secrets key names and requirements; Flow 5 embedding script and Flow 6 enriched search (module, CLI, dashboard page); Home with four live checks; README skeleton; dev container | `.streamlit/secrets.toml.example`, `requirements.txt`, `vector/01_embed_properties.py`, `vector/semantic_search.py`, `vector/02_search.py`, `app/pages/5_Semantic_Search.py`, `app/Home.py`, `README.md`, `.devcontainer/devcontainer.json` | `9594bdb`, `c916390`, `c868a14`, `947d0f2`, `87f27ce` |
| Week 3, 24 Nov | `[databricks]` secrets added to the Streamlit Cloud app; Home and all five pages checked on the cloud URL; secret scan of files and full history clean | Streamlit Cloud settings (not in the repo) | – |

Two Week 1 commits (`5ec9315` "Draft for S3", `aef1b07` "Draft for S4") were drafts for teammates to review. Sama and Mohammed Mahmood have since committed their own versions, and the code on main in `app/pages/3_Warehouse.py` and `mongodb/` is theirs.

## 2. Embedding decision (Week 1)

- **Test:** `vector/spike_local.py` embedded 10 descriptions (`vector/descriptions.json`) and the query "3-bedroom near the beach with a garden" with both models, ranked by cosine similarity. Properties 2, 5 and 8 were written to match; the other seven were deliberately different.
- **Result:** Gemini top 3 = 5, 8, 2 (3 of 3 intended matches). MiniLM top 3 = 5, 8, 6 (2 of 3): it ranked an inland villa "far from the coast" third and missed a villa "a short walk from the shoreline with a private lawn". Gemini understood the paraphrase, MiniLM did not.
- **Time:** Gemini 1.80 s per run (network call); MiniLM 0.06 s, but an 18.6 s one-off model load.
- **Deployment:** MiniLM needs sentence-transformers and PyTorch on Streamlit Community Cloud (a heavy install). Gemini needs only `google-genai` and one key in the secrets.
- **Scores:** cosine scores are not comparable across models (Gemini 0.74 vs MiniLM 0.52 for the top hit), so only the rankings were compared.
- **Locked 15 Nov** (team decision in `docs/decisions.md`): `gemini-embedding-001`, 1536 dimensions, L2-normalised; `RETRIEVAL_DOCUMENT` for stored descriptions, `RETRIEVAL_QUERY` for search text.
- **Why 1536:** it matches `vector(1536)` in the brief's Appendix H. The model's full size is 3072; asking for 1536 keeps the leading dimensions.
- **Limitation:** 10 hand-written rows show a difference but are not a benchmark.

## 3. What is embedded and why

- **Source field:** `agency_listings.property.description`, only rows where it is not NULL (18 of 18 today).
- **Why the agency schema only:** the agency `property_id` is the canonical ID in all four databases. Staging keeps the agency ID for cross-schema duplicates, and MongoDB uses `_id = property_id`. A franchise `unit` that duplicates an agency property would otherwise be embedded twice.
- **Why the description:** it is the only free-text field that says what a buyer cares about (sea view, garden, parking). Price, bedrooms and city are already structured columns, and the search returns them through the join.

## 4. Normalisation and task types

- Gemini vectors at less than 3072 dimensions are **not unit length**, so both scripts divide each vector by its L2 norm before storing or searching.
- With unit vectors, cosine similarity equals the dot product, and scores are comparable between queries.
- `01_embed_properties.py` asserts every stored vector has a norm within 0.001 of 1.0. Checked in Week 2: 18/18 rows with norm 1.0.
- **Task types:** documents and queries are embedded differently (`RETRIEVAL_DOCUMENT` vs `RETRIEVAL_QUERY`) because a short question and a long description are not the same kind of text; the model is trained to place a matching pair close together.

## 5. Table, re-runs and index (Flow 5)

Table `vector_store.property_embeddings`:

| Column | Type | Why |
|---|---|---|
| `property_id` | BIGINT PK, FK → `agency_listings.property` | One embedding per property, joinable back to the relational data |
| `description` | TEXT | The exact text that was embedded |
| `description_hash` | TEXT (SHA-256) | Detects a changed description without calling Gemini |
| `embedding` | `vector(1536)` | The normalised vector |
| `model` | TEXT | Records which model made the vector |
| `embedded_at` | TIMESTAMPTZ | When it was embedded |

- **Own schema:** `vector_store`, so nothing in S1's `agency_listings` or `franchise_office` is created or changed. `agency_listings` is only read.
- **Extension schema:** Supabase installs pgvector in the `extensions` schema. The scripts look up where `vector` lives and put that schema on the search path instead of hard-coding it.
- **Re-runnable:** the script hashes every description and embeds only new or changed ones. A second run with no changes embeds 0 rows and makes no Gemini call.
- **Batching:** up to 50 texts per Gemini call, committed per batch, so a failure halfway keeps the finished batches. On HTTP 429 (rate limit) it waits 10, 20, 40 and 80 s before giving up; any other error stops the run with the real message.
- **Upsert:** `INSERT ... ON CONFLICT (property_id) DO UPDATE` writes a whole batch in one statement with `execute_values`.
- **Index:** `property_embeddings_embedding_hnsw_idx`, HNSW with `vector_cosine_ops`, which matches the `<=>` cosine distance operator used by the search.
  - Why HNSW rather than IVFFlat: HNSW needs no training step, so it can be built on a small or empty table and stays correct as rows are added. IVFFlat builds its lists from the data present at creation, so it should be created after loading and rebuilt as data grows.
  - Honest limit: with 18 rows PostgreSQL may scan the table instead of using the index. The index is there for growth, not for speed today.

## 6. Enriched search (Flow 6)

One SQL statement in `vector/semantic_search.py`:

1. CTE `nearest` takes the k closest rows: `ORDER BY embedding <=> query LIMIT k`. Ordering directly on the vector table is the shape the HNSW index can serve.
2. `JOIN agency_listings.property` for address, city, type and bedrooms.
3. `LEFT JOIN LATERAL` picks **one** listing per property: the most recent (`listed_at DESC NULLS LAST, listing_id DESC`), with its agent from `agency_listings.agent`. One row per property even if it was listed several times; `LEFT` keeps a property that has no listing (price and agent shown as "—").
4. `similarity = 1 − cosine distance`, so 1.0 means the same meaning and higher is better.

- The query text is embedded with `RETRIEVAL_QUERY` and normalised the same way as the documents.
- The module has no Streamlit code, so the CLI (`vector/02_search.py`) and the page share exactly the same logic.
- Example: "3-bedroom near the beach with a garden" → 1018 Villa, Diyar Al Muharraq (76.7%), 1006 Apartment, Amwaj Islands (71.5%), 1013 Townhouse, Isa Town (71.5%), 1003 Villa, Saar (69.7%), 1009 Villa, Janabiyah (69.6%). All five are 3-bedroom, each with its asking price and agent.

The numbers above are from 17 Nov 2026, with the first embedding model. With MiniLM the order is 1006, 1018, 1014, 1007, 1011 (section 12); the image shows that search on the cloud page.

![Semantic Search page: "3-bedroom near the beach with a garden", top 5 with match score, asking price and agent (captured 23 Dec 2026)](img/S5_2026-12-23_fig37_semantic_search.png)

## 7. Dashboard: Home and Semantic Search pages

**Home (`app/Home.py`, Flow 7)**
- Four live checks, one per database: count of `agency_listings.property` (Supabase), `real_estate.bronze.agency_listings__property` (Databricks SQL warehouse), `real_estate.property_interest` (MongoDB Atlas) and `vector_store.property_embeddings` (pgvector). Each shows green/red, row count and response time.
- Each check has its own try/except, so one failing database never hides the others.
- A failure shows only the error **type**, because database error messages can contain the host or user name.
- Results are cached for 60 s; "Re-run checks" clears the cache and reconnects.
- Short-lived PostgreSQL connections (open, count, close) because the session pooler has few slots.
- The Databricks host secret is stored with `https://`; Home strips it because the SQL connector needs the bare host name. A stopped serverless warehouse can take up to a minute to start, so that check retries for 60 s.
- The page list is read from `app/pages/`, so it stays current as teammates add pages.
- Since 23 Dec 2026 the four checks sit in the sidebar of every page ("Are the databases awake?"): Awake, Asleep or Error, the time of the last check and a Check again button. No row count, host name or raw error is shown.

**Semantic Search (`app/pages/5_Semantic_Search.py`, Flow 6)**
- Text box, a 1–10 results slider and a Search button; results in a table (rank, similarity %, property, city, type, bedrooms, asking price in BHD, agent).
- One Gemini client and one database connection per app (`st.cache_resource`), reused across reruns. The connection uses autocommit, so no transaction is left open on the pooler; if the pooler dropped it, the page reconnects once and retries.
- Results are cached for 5 minutes per (query, k) (`st.cache_data`), so repeating a search costs no Gemini quota.
- Errors show only the HTTP code (Gemini) or the error type (database); the key and host are never shown.

![Home page on the cloud URL: the street of homes, with the database status in the sidebar (captured 25 Dec 2026)](img/S5_2026-12-25_fig28a_home.png)

## 8. Deployment, secrets and platform

- **Hosting:** Streamlit Community Cloud, private app (invited viewers), deployed from `main` of `it8417-group4/it8417-real-estate`. URL: https://it8417-real-estate-aeur5nczrkxyow4fs4wxs7.streamlit.app. The app sleeps after 12 hours without traffic.
- **Secrets contract:** key names in `.streamlit/secrets.toml.example`: `SUPABASE_POOLER_URL`, `MONGODB_URI`, `GEMINI_API_KEY`, and `[databricks]` `host`, `http_path`, `warehouse_id`, `token`, `job_id`. Values live only in the group KeePassXC vault, each member's git-ignored `.streamlit/secrets.toml` and the Streamlit Cloud app settings. Every page reads `st.secrets`; the CLI scripts read the same local file.
- **`.gitignore`:** excludes `.env`, `.env.*`, `.streamlit/secrets.toml`, `*.kdbx`, `*.pem`, `*.key`.
- **Supabase:** session pooler connection string, because the direct connection is IPv6-only and Streamlit Cloud needs IPv4 (team decision 15 Nov).
- **MongoDB Atlas:** Network Access allows 0.0.0.0/0 because Streamlit Cloud has no fixed outbound IP; database authentication is still required (my decision, 17 Nov).
- **Dev container:** `.devcontainer/devcontainer.json` (Python 3.11) installs `requirements.txt` and starts the app, so the project also runs in GitHub Codespaces.
- **Deploy checks:** 22 Nov, all six pages loaded and the secret scan of all files and commits was clean, but Databricks was "not configured" on the cloud and the Warehouse page stopped with a KeyError on `st.secrets["databricks"]`. 24 Nov: `[databricks]` block added in the Cloud settings, Home's Databricks check green, all six pages load; secret scan of all tracked files and full history clean.

## 9. Planned figures

| Figure | Section | What | Where |
|---|---|---|---|
| 11 | 2.4 | `property_embeddings` rows | Supabase → Table Editor → `vector_store.property_embeddings` |
| 12 | 2.4 | count, `vector_dims` = 1536, `vector_norm` ≈ 1, HNSW index | Supabase → SQL Editor (query in the Week 3 plan) |
| 13 | 2.4 | Embedding run: read / embedded / skipped | Terminal → `python vector/01_embed_properties.py` |
| 14 | 2.4 | Enriched CLI search | Terminal → `python vector/02_search.py "3-bedroom near the beach with a garden"` |
| 28 | 6.1 | Home with four green checks | Cloud URL, address bar visible |
| 37 | 6.6 | Semantic Search results for the same query | Cloud URL, address bar visible |
| 38 | App. B | Commits per member | `git shortlog -sn --no-merges main` on Fri 27 Nov |

The screenshots above are local runs from Week 2; Figures 28 and 37 must be retaken on the cloud URL.

## 10. Limitations (for section 7)

- Only 18 descriptions, so the HNSW index is not exercised and search quality is shown by examples, not measured.
- Embeddings are refreshed by running `01_embed_properties.py` by hand; Sync now does not re-embed, and an embedding is kept if its description later becomes NULL.
- The search depends on the Gemini free tier (network call per new query, rate limits); results are cached for 5 minutes to save quota.
- Franchise `unit` descriptions are not embedded; they are reached through the canonical agency ID.

## 11. Sources (for section 8)

- pgvector: https://github.com/pgvector/pgvector
- Gemini API embeddings: https://ai.google.dev/gemini-api/docs/embeddings
- Streamlit secrets management: https://docs.streamlit.io/develop/concepts/connections/secrets-management
- Streamlit caching: https://docs.streamlit.io/develop/concepts/architecture/caching
- Supabase connecting to Postgres (session pooler): https://supabase.com/docs/guides/database/connecting-to-postgres

## 12. Week 4: local MiniLM embeddings (2 Dec 2026)

**Why.** Tutor feedback: use a local model, no external embedding API. Logged in `docs/decisions.md` (2 Dec 2026); details in `docs/embedding_decision.md`.

**What changed**
- Model `sentence-transformers/all-MiniLM-L6-v2`, run on the CPU in our own process: 384 dimensions, `normalize_embeddings=True`, cosine distance `<=>`, HNSW `vector_cosine_ops` index.
- Same model and the same function (`embed()` in `vector/semantic_search.py`) for descriptions and queries. MiniLM has no document/query task types, so `RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY` are gone.
- The column became `vector(384)`. Old vectors cannot be converted, so `python vector/01_embed_properties.py --rebuild` clears them, alters the column, re-embeds all rows and rebuilds the index in one transaction. Without `--rebuild` the script refuses to run on a column of the wrong size.
- Re-runs now compare the model as well as the description hash, otherwise a model change would skip every row.
- No API key: `GEMINI_API_KEY` and `google-genai` removed. The weights (about 90 MB) download from Hugging Face once per machine; inference is local.
- Streamlit Cloud: `requirements.txt` installs CPU-only PyTorch on Linux (direct wheel URL, Python 3.12–3.14); Cloud runs Python 3.13 with `uv`. The page loads the model once for all users (`st.cache_resource`).
- Backup of the 18 Gemini rows taken first (CSV outside the repo, checked identical to the table and the project ref).
- Commits: `415313a` (requirements), `3b15454` (switch).

**Verified on 2 Dec 2026 (real table)**
- 18 rows, `vector_dims` = 384, `vector_norm` = 1.0000 for every row, model all-MiniLM-L6-v2, index `property_embeddings_embedding_hnsw_idx` present; primary key and foreign key kept.
- Rebuild run: Properties read 18, Embedded 18, Skipped 0, Rows in table 18. A normal re-run embeds 0.
- Tested on a temporary copy first: a simulated failure after the writes left the old table unchanged (rollback).

**Search examples (similarity = 1 − cosine distance)**
- "3-bedroom near the beach with a garden": 1006 Amwaj Islands (0.634), 1018 Diyar Al Muharraq (0.627), 1014 Sanad (0.578), 1007 Janabiyah (0.543), 1011 Busaiteen (0.514).
- "2-bedroom flat in the city with parking": 1001 Seef (0.509), 1017 Seef (0.485), 1006 (0.482), 1015 Muharraq (0.465), 1018 (0.436).
- Scores are lower than Gemini's (0.77 top hit in Week 2); scores are not comparable across models.

**Limitations (for section 7)**
- MiniLM ranks by meaning and does not filter: 1006 (seafront, no garden) ranks just above 1018 (near the beach, private garden); 1017 has one bedroom but ranks second for a 2-bedroom query.
- In the Week 1 spike MiniLM found 2 of 3 intended matches against Gemini's 3 of 3: a quality trade for a local model.
- Memory: about 590 MB for one process with the model loaded (measured on Windows), against a Streamlit Cloud limit of about 2.7 GB.
- Longest description is 48 tokens, below the 256-token limit, so nothing is truncated.
- Query embedding takes about 8 ms; most of a search is the database round trip (about 150 ms each to eu-north-1).

**Figures to retake (Week 4 names)**
| Figure | What | How |
|---|---|---|
| 11 | Table rows | Supabase → Table Editor → `vector_store.property_embeddings`, model column visible |
| 12 | Check query: 18, 384, 1.0, index | SQL Editor: `select count(*) as rows, min(vector_dims(embedding)) as min_dims, max(vector_dims(embedding)) as max_dims, round(min(vector_norm(embedding))::numeric, 4) as min_norm, round(max(vector_norm(embedding))::numeric, 4) as max_norm, min(model) as model, (select indexname \|\| ' ' \|\| substring(indexdef from 'USING .*') from pg_indexes where schemaname = 'vector_store' and indexname like '%hnsw%') as hnsw_index from vector_store.property_embeddings;` |
| 13 | Embedding run with the local model | Terminal: `python vector/01_embed_properties.py`, normal re-run after the `--rebuild` (18 read, 0 embedded, 18 skipped). The rebuild itself printed 18 embedded |
| 14 | CLI search | Terminal: `python vector/02_search.py "3-bedroom near the beach with a garden"` |

Captured 25 Dec 2026: [Figure 11](img/S5_2026-12-25_fig11_property_embeddings.png), Figure 12 [query](img/S5_2026-12-25_fig12a_vector_query.png) and [result](img/S5_2026-12-25_fig12b_vector_result.png). Captured 22 Dec 2026: [Figure 13](img/S5_2026-12-22_fig13_embed_run.png); [Figure 14](img/S5_2026-12-05_fig14_cli_search.png) retaken 5 Dec 2026 without the terminal tab bar.

**Sources for section 8:** sentence-transformers documentation https://www.sbert.net ; model card https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 ; PyTorch CPU wheels https://download.pytorch.org/whl/cpu ; remove the Gemini API embeddings entry.

## 13. Week 4 after the freeze (5 Dec 2026, updated 22 Dec 2026)

**Table B1: commits per member on main.** Counted 22 Dec 2026 with `git shortlog -sn --no-merges main` at `5e292fc`. The count includes the completion work of 22 Dec, which Ahmed (S2) committed for all five areas by agreement with the team. Two members committed under a second git name once, so their rows add both.

| Member | GitHub | Git author name(s) | Commits | Main folders |
|---|---|---|---|---|
| Ahmed (S2) | `Ahmed-bh04` | Ahmed Aqeel Ahmed Ebrahim Ramadhan | 70 | `databricks/` (bronze, staging), `etl/`, `app/ui.py` and the restyle of every page, `docs/` |
| Sama (S3) | `samanassar30-collab` | Sama | 33 | `databricks/` (gold, job), `app/pages/3_Warehouse.py`, `docs/` |
| Ammar (S1) | `3mmarz` | Ammar (35), 3mmarz (2) | 37 | `sql/`, `app/pages/1_Operational.py`, `docs/` |
| Mohammed Sami (S5) | `NotHemo` | NotHemo (31), Mohammed Sami (1) | 32 | `vector/`, `app/Home.py`, `app/pages/5_Semantic_Search.py`, `requirements.txt`, `README.md` |
| Mohammed Mahmood (S4) | `mohd22731` | mmahmoud | 25 | `mongodb/`, `app/pages/4_Buyer_Interest.py`, `docs/` |
| **Total** | | | **197** | |

Commits made after `5e292fc` (this table, final notes) are not in the count. The report counts again on 24 December 2026, at the end of the work (Table B1 and Figure 38 of the report).

**Figure 38.** Commits per member on main from `git shortlog -sn --no-merges main` at `5e292fc` (captured 22 Dec 2026). [Image](img/S5_2026-12-22_fig38_commits_per_member.png)

**6.1: design lines of 5 Dec, replaced on 22 Dec by the design in `docs/design.md` (use Ahmed's own two sentences if he has sent them).** Ahmed (S2) restyled every page with one design system, Corona, set in `.streamlit/config.toml` and the shared `app/ui.py`. Each chart now answers a question a website user has, such as space for the money or weekly viewings per office, instead of showing ETL statistics. (38 words. 6.1 + 6.6 was 233 of 200–250 words, so cut about 20 words from 6.1, for example the secret key list, which is in the README.)

**Figures 28 and 37 (retaken 23 Dec 2026 in the final structure, on the cloud URL, Dark mode, address bar visible).**
- **Figure 28.** Home page: (a) the street of homes, the key figures and the database status in the sidebar, (b) the map, the price chart and the way to the other pages (captured 25 Dec 2026). [Image a](img/S5_2026-12-25_fig28a_home.png), [image b](img/S5_2026-12-25_fig28b_home_story.png)
- **Figure 37.** Semantic Search: results for "3-bedroom near the beach with a garden" from the local all-MiniLM-L6-v2 model, with match score, address, price and agent (captured 23 Dec 2026). [Image](img/S5_2026-12-23_fig37_semantic_search.png)
