# Week 3 — End-to-End Integration Test

**Project:** IT8417 Real Estate Listings
**Coordinator:** Mohammed Mahmood (S4)

## Integration Test Results

| Flow | Test | Result | Date | Tester |
|---|---|---|---|---|
| 1 | Add viewing and run Sync Now | PASS (S3 evidence) | 25 Nov 2026 | Sama (S3) |
| 2 | Re-run MongoDB property import | PASS | 25 Nov 2026 | Mohammed Mahmood (S4) |
| 3 | Add buyer comment and favourite | PASS | 25 Nov 2026 | Mohammed Mahmood (S4) |
| 4 | Run MongoDB to PostgreSQL sync-back | PASS | 27 Nov 2026 | Mohammed Mahmood (S4) |
| 5 | Verify pgvector property embeddings | PASS (S5 evidence) | 25 Nov 2026; MiniLM rebuild 2 Dec 2026 | Mohammed Sami (S5) |
| 6 | Run semantic property search | PASS (S5 evidence) | 17 Nov 2026; MiniLM search 5 Dec 2026 | Mohammed Sami (S5) |
| 7 | Verify all Streamlit Cloud pages | PASS (S5 page-load evidence) | 24 Nov 2026; redesigned pages 3–13 Dec 2026 | Mohammed Sami (S5) |

## Evidence and Notes
Flows 1–7 have recorded PASS results within their tested scopes.
Flows 1, 5, 6 and 7 use teammates' documented evidence.
Flow 6 was verified locally; Flow 7 verified cloud page loading.
Not every dashboard interaction was tested end-to-end.
### Flow 2 — PostgreSQL to MongoDB

**Date:** 25 November 2026
**Tester:** Mohammed Mahmood (S4)
**Result:** PASS

- PostgreSQL properties: 18
- MongoDB matching documents: 18
- New documents inserted: 0
- Property 1001 comments preserved: 3
- Property 1001 average rating: 3.33
- Property 1001 favorites preserved: 3

**Commands tested:**
- `python mongodb/01_import.py`
- `python mongodb/05_aggregations.py`

**Conclusion:** The re-import preserved existing buyer
comments and favorites without creating duplicate documents.
### Flow 3 — MongoDB Buyer Comments and Favourites

**Date:** 25 November 2026
**Tester:** Mohammed Mahmood (S4)
**Result:** PASS

**Property tested:** 1018

| Metric | Before | After |
|---|---|---|
| Favorites | 1 | 2 |
| Comments | 0 | 1 |
| Average rating | No ratings | 5.0 / 5 |

**Test comment:**
- Buyer: S4 Integration Test
- Text: Flow 3 test - 25 Nov 2026
- Rating: 5

**Conclusion:** The deployed Streamlit Buyer Interest
dashboard successfully updated MongoDB Atlas.

**Cleanup:** PASS — Verified on 27 November 2026.

- Property 1018 favourites restored to 1.
- Property 1018 comments restored to 0.
- Test comment successfully removed.
- No remaining test data.

### Flow 4 — MongoDB to PostgreSQL Sync-back

**Date:** 27 November 2026
**Tester:** Mohammed Mahmood (S4)
**Result:** PASS

- Script: `mongodb/07_sync_back.py`
- MongoDB properties: 18
- PostgreSQL properties: 18
- Invalid property references: 0
- Summary rows synchronized: 18
- Transaction committed successfully.

**Post-sync verification:**

| Property ID | Comments | Average Rating | Favorites |
|---|---:|---:|---:|
| 1001 | 3 | 3.33 | 3 |
| 1018 | 0 | NULL | 1 |

PostgreSQL synchronization timestamps were updated
on 27 November 2026.

**Conclusion:** Buyer-interest summaries were
successfully synchronized from MongoDB Atlas to
PostgreSQL without modifying the original
property or listing tables.
### Flow 1 — PostgreSQL to Databricks Sync Now

**Date:** 24–25 November 2026
**Tester:** Sama (S3)
**Result:** PASS (verified from teammate evidence)

- Test viewing ID: 4031
- Bronze records: 159 → 160
- Staging viewings: 57 → 58
- Gold fact_viewing: 57 → 58
- Databricks job completed in 218 seconds.
- Warehouse chart evidence recorded.

**Evidence:**
- `docs/report_notes/S3_sama.md`; newest images, from the run of 23 Dec 2026 (144 s, 162 → 163, 60 → 61, 60 → 61): `docs/report_notes/img/S3_2026-12-23_fig32_before.png`, `S3_2026-12-23_fig33_after.png`. The earlier images are in the git history.

**Conclusion:** The live Sync Now test successfully
refreshed the Databricks warehouse after a new
PostgreSQL viewing was added.

Source: `docs/report_notes/S1_week3_factpack.md`.
### Flow 5 — PostgreSQL to pgvector Embeddings

**Result:** PASS (verified from teammate evidence)
**Owner:** Mohammed Sami (S5)

- Source: `agency_listings.property.description`
- Target: `vector_store.property_embeddings`
- Script: `vector/01_embed_properties.py`
- Model: local `all-MiniLM-L6-v2` since 2 Dec 2026 (the 25 Nov test used the earlier embedding model)
- Dimensions: 384
- Stored embeddings: 18/18 properties
- L2 normalization: 18/18 verified in Week 2
- Index: `property_embeddings_embedding_hnsw_idx`
- Live database count recorded on 25 November 2026.

**Evidence:**
- `docs/report_notes/S5_sami.md`
- `docs/report_notes/S1_week3_factpack.md`

**Conclusion:** The documented embedding process
successfully populated pgvector using the original
PostgreSQL property IDs.

This result uses S5's recorded tests and the team's
live database evidence, not a new S4 execution.
### Flow 6 — pgvector Semantic Search

**Date:** 17 November 2026
**Tester:** Mohammed Sami (S5)
**Result:** PASS (verified from teammate evidence)

- Scripts: `vector/semantic_search.py` and `vector/02_search.py`
- Dashboard: `app/pages/5_Semantic_Search.py`
- Query: "3-bedroom near the beach with a garden"
- Results returned with similarity scores and property details.

**Example results:**

| Property ID | Location | Similarity |
|---|---|---:|
| 1018 | Diyar Al Muharraq | 76.7% |
| 1006 | Amwaj Islands | 71.5% |
| 1013 | Isa Town | 71.5% |

**Evidence:**
- `docs/report_notes/S5_sami.md`
- `docs/report_notes/img/S5_2026-12-23_fig37_semantic_search.png` (the same search with the MiniLM model on 23 Dec 2026; the image of 17 Nov is in the git history)

**Conclusion:** The local semantic search test successfully
retrieved similar properties from pgvector and enriched
the results with PostgreSQL property information.

This result uses S5's recorded evidence, not a new
S4 execution or a live Streamlit Cloud test.
### Flow 7 — Streamlit Cloud Integration

**Date:** 24 November 2026
**Tester:** Mohammed Sami (S5)
**Result:** PASS (page loading, verified from teammate evidence)

- Platform: Streamlit Community Cloud
- Home and all five dashboard pages loaded successfully.
- Supabase PostgreSQL connected successfully.
- Databricks Cloud secrets were configured.
- Home's Databricks check turned green.
- Earlier Warehouse page KeyError was resolved.
- Buyer Interest interactions were separately tested
  by S4 on 25 November 2026.

**Evidence:**
- `docs/report_notes/S5_sami.md`
- `docs/report_notes/S1_week3_factpack.md`

**Limitation:** Successful page loading does not prove
that every interactive feature was tested. The
cloud screenshots of every page were added later (report Figures 28 to 37).

**Conclusion:** The deployed Streamlit application
successfully loaded Home and all five role pages
after the Databricks configuration issue was fixed.

## Re-test before submission (22 December 2026)

**Tester:** Ahmed (S2). The scripts were run again from `main` against the live databases, and flows 1 and 7 on the cloud URL.

| Flow | Command | Result on 22 Dec 2026 | Status |
|---|---|---|---|
| 1 | Sync now on the live Warehouse page | Job succeeded in 181 s; bronze 162, `stg_viewing` 60 and `fact_viewing` 60 before and after (no new source rows); last run 22 Dec 06:59 UTC | PASS |
| 2 | `python mongodb/01_import.py` | 18 properties read, 0 inserted, 18 updated, 18 matching documents; property 1001 keeps 3 comments and 3 favourites | PASS |
| 3 | `python mongodb/04_crud.py` | Test comment added, rating changed, favourite raised by one, then all three undone | PASS |
| 4 | `python mongodb/07_sync_back.py` | 18 summaries synchronised, 0 invalid property references | PASS |
| 5 | `python vector/01_embed_properties.py` | 18 read, 0 embedded, 18 skipped as unchanged; 18 rows, 384 dimensions, norm 1.0 | PASS |
| 6 | `python vector/02_search.py "3-bedroom near the beach with a garden"` | Top 5 with price and agent: 1006 (0.634), 1018 (0.627), 1014 (0.578), 1007 (0.543), 1011 (0.514) | PASS |
| 7 | All six pages on the cloud URL | Every page loads live data; Home shows four green checks | PASS |

Indexes on the same day (`python mongodb/06_indexes.py`): the inspection query examines 11 documents with a collection scan and 2 with `property_id_1`; the favourites query examines 0 documents and 5 index keys.

## Check after the new page structure (23 December 2026)

**Tester:** Ahmed (S2), on the cloud URL after the merge to `main`.

| Flow | Action | Result on 23 Dec 2026 | Status |
|---|---|---|---|
| 1 | Add TEST viewing 4034 on Operational, then Sync now on Warehouse | Viewings 33 → 34; job finished in 144 s; bronze 162 → 163, `stg_viewing` 60 → 61, `fact_viewing` 60 → 61 | PASS |
| 1 | Delete the TEST viewing, then Sync now again | Job finished in 137 s; counts back at 162, 60 and 60; no TEST row of this check left in any of the four databases | PASS |
| 3 | Three sample comments on home 1006 through the Buyer Interest form | Saved with ratings 5, 4 and 3; the page shows 3 comments and 4.0 of 5 | PASS |
| 4 | `python mongodb/07_sync_back.py` | 18 summaries synchronised; comment count and average match for all 18 homes in MongoDB and PostgreSQL | PASS |
| 6 | Search "3-bedroom near the beach with a garden" | Home 1006 first (63%), then 1018, 1014, 1007 and 1011 | PASS |
| 7 | All six pages | Every page loads live data without an error; the sidebar shows all four databases awake | PASS |
| 7 | Story mode off, then on, on all six pages | Off hides the story lines, the marks and the page links and keeps the charts, forms and search results; the choice stays when the page changes; the switch is locked while Sync now runs | PASS |

The buyer names and comments are sample data, like the rest of the dataset. The three comments replace an older test comment on home 1006.

## Final check before submission (24 December 2026)

**Tester:** Ahmed (S2). Flows 1, 3, 6 and 7 on the cloud URL, flows 2, 4 and 5 with the scripts from `main`, all against the live databases.

| Flow | Action | Result on 24 Dec 2026 | Status |
|---|---|---|---|
| 1 | Add TEST viewing 4034 with the Operational form, then Sync now | Viewings 33 → 34; job finished in 181 s; bronze 162 → 163, `stg_viewing` 60 → 61, `fact_viewing` 60 → 61; the viewings-by-office chart shows one more agency viewing; 14 of 14 quality checks pass | PASS |
| 1 | Delete the TEST viewing, then Sync now again | Job finished in 139 s; counts back at 162, 60 and 60 | PASS |
| 2 | `python mongodb/01_import.py` | 18 properties read, 0 inserted, 18 updated, 18 matching documents | PASS |
| 3 | Two favourites and a comment with a rating of 4 on home 1015, Buyer Interest page | Favourites 0 → 2, comments 0 → 1, average 4.0; the same values are in MongoDB Atlas | PASS |
| 4 | `python mongodb/07_sync_back.py` with the test data, then again without it | 18 summaries each time; home 1015 has 1 comment, 4.0 and 2 favourites in PostgreSQL, then 0, no rating and 0; all 18 homes match | PASS |
| 5 | `python vector/01_embed_properties.py` | 18 read, 0 embedded, 18 skipped as unchanged | PASS |
| 6 | Search "3-bedroom near the beach with a garden", page and command line | Home 1006 first (0.634), then 1018, 1014, 1007 and 1011, with price and agent | PASS |
| 7 | All six pages with every filter, tab, switch, form and button | No error on any page; all four databases awake | PASS |

The forms also refuse wrong input: a viewing without a buyer name, an offer without a price and an empty comment are not saved.

**Found and fixed:** a new favourite or comment took about 13 seconds to appear, because the Buyer Interest page opened new database connections on every click. It now keeps one MongoDB client and needs about 2 seconds.

All test data was removed afterwards.

## Test of the new MongoDB queries (25 December 2026)

**Tester:** Ahmed (S2), on the cloud URL after the push to `main` and with the scripts from `main`.

| Flow | Action | Result on 25 Dec 2026 | Status |
|---|---|---|---|
| 1 | Add TEST viewing 4034 with the Operational form, then Sync now | Viewings 33 → 34; job finished in 182 s; bronze 162 → 163, `stg_viewing` 60 → 61, `fact_viewing` 60 → 61 | PASS |
| 1 | Delete the TEST viewing, then Sync now again | Job finished in 136 s; counts back at 162, 60 and 60 | PASS |
| 3 | A TEST comment and TEST favourites on Buyer Interest | Both rankings on the page change at once; a comment without a name is refused | PASS |
| 3 | "What do the inspection reports say?" for homes 1006, 1001 and 1015 | 1 report, 2 reports, and the message "Home 1015 has no inspection report yet." | PASS |
| 6 | Search "3-bedroom near the beach with a garden" | Home 1006 first (63%), level with 1018 | PASS |
| 7 | All six pages in Dark and in Light mode | No error on any page; all four databases awake | PASS |

**Indexes** (`python mongodb/06_indexes.py`, which imports the two queries of the dashboard from `app/interest_queries.py` and gives no index hint):

| Dashboard query | Index chosen by MongoDB | With the index | Collection scan |
|---|---|---|---|
| Homes with the most favourites | `favorites_desc_id_asc` | 0 documents, 2 keys | 18 documents |
| Inspection reports of home 1001 | `property_id_1` | 2 documents, 2 keys | 11 documents |

**CRUD** (rows changed by each step):

| Script | Create | Read | Update | Delete | After the script |
|---|---|---|---|---|---|
| `sql/04_crud_agency.sql` | 1 agent, 1 property, 1 listing, 2 viewings | Listing 9501 with 2 viewings and 0 offers | 1 viewing, 1 listing | 2 viewings, 1 listing, 1 property, 1 agent | Rolled back; 15, 18, 18 and 33 rows as before |
| `sql/05_crud_franchise.sql` | 1 realtor, 1 unit, 1 prospect, 2 showings | Unit 9002 with 2 showings and 1 prospect | 1 showing, 1 prospect, 1 unit | 2 showings, 1 prospect, 1 unit, 1 realtor | Rolled back; 15, 18, 15 and 30 rows as before |
| `mongodb/04_crud.py` | Comment added to home 1001 (3 → 4) | Document read back after each step | Rating 5 → 4, favourites 3 → 4 | Test comment removed, favourites back to 3 | Document the same as before |

All test data was removed afterwards.
