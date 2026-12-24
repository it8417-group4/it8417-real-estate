# Week 2 Report — Mohammed Mahmood (S4)
**Project:** IT8417 Real Estate Listings  
**Role:** S4 — MongoDB Integration and Buyer Interest  
**Reporting period:** 16–22 November 2026

## 1. Overview

During Week 2, I developed and tested the MongoDB integration for the Real Estate Listings project. My work covered importing PostgreSQL properties, preserving buyer interest data, extending MongoDB collections, performing CRUD operations, creating aggregations and indexes, implementing the Buyer Interest Dashboard, and synchronizing MongoDB summaries back to PostgreSQL.

## 2. Flow 2 — PostgreSQL to MongoDB Import

**Script:** `mongodb/01_import.py`

I reworked the import script using functions for PostgreSQL extraction and MongoDB bulk upsert.

The import preserves the original PostgreSQL `property_id` as MongoDB `_id` and uses `$set` to update imported fields while preserving existing buyer comments and favorites.

**Verified results:**

- PostgreSQL properties: 18
- Matching MongoDB documents: 18
- No duplicate documents after re-import
- Existing buyer comments and favorites preserved
- Import timestamp added using `imported_at`
- Missing listing prices handled

**Result:** Flow 2 successfully tested.

## 3. Flow 3 — MongoDB Extensions

**Scripts:** `mongodb/02_extend.py` and `mongodb/03_inspection_reports.py`

I implemented buyer comments, ratings, favorites, and a separate inspection reports collection.

**Verified results:**

- 18 property documents
- 12 properties containing buyer comments
- 11 inspection reports
- No invalid property references
- Re-running the extension scripts did not create duplicate seed records

**Result:** Flow 3 successfully tested.

## 4. MongoDB CRUD Operations

**Script:** `mongodb/04_crud.py`

I implemented and tested:

- Create: `$push` a buyer comment
- Read: `find_one()` to retrieve property details
- Update: `$set` a rating and `$inc` favorites
- Delete: `$pull` a specific test comment

All four operations were tested successfully using Property 1001. The CRUD test also restored its temporary favorite increment.

## 5. Aggregations and Indexing

**Scripts:** `mongodb/05_aggregations.py` and `mongodb/06_indexes.py`

I developed aggregation pipelines to calculate average buyer ratings, count rated comments and identify the five most-favorited properties.

I also tested indexing performance using MongoDB `explain()`.

| Index test | Without index | With index |
|---|---:|---:|
| Favorites query — documents examined | 18 | 0 |
| Favorites query — keys examined | 0 | 5 |
| Inspection query — documents examined | 11 | 2 |
| Inspection query — keys examined | 0 | 2 |

The indexing tests demonstrated more efficient access for the selected queries on the project dataset.

## 6. Buyer Interest Dashboard

**File:** `app/pages/4_Buyer_Interest.py`

I implemented a Streamlit dashboard integrating PostgreSQL and MongoDB Atlas.

The dashboard supports property selection, property address and asking price, buyer comments, average ratings, favorites, a Favorite button and an Add Buyer Comment form.

The application was tested locally and on Streamlit Cloud.

**Verified Property 1001 example:**

- Asking price: BHD 85,000
- Comments: 3
- Average rating: 3.3/5
- Favorites: 3

Database credentials are accessed using Streamlit secrets rather than being stored in the dashboard source code.

## 7. Flow 4 — MongoDB to PostgreSQL Sync-back

**Script:** `mongodb/07_sync_back.py`

I implemented a sync-back process that calculates buyer-interest summaries from MongoDB and writes them to Ammar's PostgreSQL target table:

`agency_listings.property_interest_summary`

The process uses PostgreSQL UPSERT to avoid duplicate summary rows.

**Verified results:**

- 18 MongoDB property IDs matched PostgreSQL property IDs
- PostgreSQL permissions and RLS behavior checked
- Dry-run transaction succeeded and was rolled back
- Live sync committed successfully
- 18 summary rows verified in Supabase SQL Editor

Property 1001 after synchronization:

- Comment count: 3
- Average rating: 3.33
- Favorites count: 3
- Synchronization timestamp recorded

The sync-back writes to the summary table without updating the original property or listing tables.

## 8. Evidence

The following evidence should be included in the final report:

1. Flow 2 re-import verification showing 18 matching properties and preservation of buyer data
2. Flow 3 inspection report and comment verification
3. CRUD operation results
4. Aggregation results
5. Index performance comparison
6. Deployed Streamlit Buyer Interest Dashboard
7. Supabase SQL Editor showing 18 synchronized summary rows
8. GitHub commits showing the completed S4 scripts

### Evidence Screenshots

Figures 1, 4, 5 and 7 were captured again on 22 December 2026 and Figure 6 on 23 December 2026 (completed by Ahmed); Figures 2, 3 and 8 are the November captures, cropped to the project content.

**Figure 1 — Flow 2 Import**

![Flow 2](img/S4_2026-12-22_fig26_import.png)

**Figure 2 — Flow 3 Extensions**

![Flow 3](../img/s4_flow3_extensions.png)

**Figure 3 — CRUD Operations**

![CRUD](../img/s4_crud.png)

**Figure 4 — Aggregations**

![Aggregations](img/S4_2026-12-22_fig10_aggregations.png)

**Figure 5 — Indexing**

![Indexes](img/S4_2026-12-25_fig09e_explain_counts.png)

**Figure 6 — Buyer Interest Dashboard**

![Dashboard](img/S4_2026-12-25_fig35a_buyer_interest.png)

**Figure 7 — Flow 4 Sync-back**

![Supabase](img/S4_2026-12-22_fig27_sync_back.png)

**Figure 8 — GitHub Commits**

![GitHub](../img/s4_github_commits.png)

## 9. Conclusion

I completed and tested the Week 2 MongoDB integration work, including the optional Flow 4 sync-back. The final implementation demonstrates bidirectional data integration between PostgreSQL and MongoDB, with a working Streamlit dashboard for buyer-interest information.

All implementation files were committed and pushed to the team's GitHub `main` branch.

## 2.3 MongoDB Database Design and Justification

MongoDB Atlas serves as the project's NoSQL database for buyer engagement, complementing operational PostgreSQL. The `real_estate.property_interest` collection holds one document per agency property, with MongoDB `_id` equal to PostgreSQL `property_id`. This maintains consistent identifiers across both databases. The import script (`mongodb/01_import.py`) reads property addresses and asking prices, including properties without listings. Bulk upserts update imported fields using `$set`, preserving existing buyer data and preventing duplicate property documents.

Buyer interactions are embedded within each property document. The `buyer_comments` array stores buyer names, comments, ratings and timestamps, while `favorites` maintains a numerical counter. This design enables efficient property-level retrieval without additional joins, although growing comment arrays could eventually require a different approach.

The separate `inspection_reports` collection supports multiple inspections per property. Each report includes inspection details and a `property_id` reference to the corresponding property document. Unlike PostgreSQL foreign keys, MongoDB does not automatically enforce this relationship.

Two indexes support common queries. The `favorites_desc_id_asc` compound index enables the top-five favourites ranking. Testing examined five index keys and zero documents. The `property_id_1` index on inspection reports reduced documents examined from 11 to 2 during the tested lookup. These results reflect the project's small demonstration dataset.

## 5. Data Pipelines and Integration Scenarios

The Real Estate Listings platform integrates four database technologies: PostgreSQL for operational records, Databricks for analytics, MongoDB Atlas for buyer engagement, and PostgreSQL pgvector for semantic search. Seven integration flows connect these components. The team verified each flow within its documented scope during Weeks 2 and 3, using execution results, database checks and application evidence. Property identifiers are preserved wherever data moves between systems.

### Flow 1 — PostgreSQL to Databricks

Ahmed (S2) manages extraction and staging, while Sama (S3) manages the gold warehouse and Sync Now workflow. Operational data from eight PostgreSQL tables in `agency_listings` and `franchise_office` is extracted to `real_estate.bronze` using `databricks/02_extract_bronze.py`, then standardized in staging before loading the analytical warehouse.

A user triggers the pipeline through **Sync Now** on the Streamlit Warehouse page (`app/pages/3_Warehouse.py`). Canonical property identifiers and viewing records are retained through transformation. On 24–25 November, Sama tested viewing ID `4031`: bronze records increased from 159 to 160, staging viewings from 57 to 58, and gold `fact_viewing` rows from 57 to 58. The Databricks job completed in 218 seconds, demonstrating the viewing-to-warehouse refresh.

### Flow 2 — PostgreSQL to MongoDB

Mohammed Mahmood (S4) implemented `mongodb/01_import.py`, which manually imports `agency_listings.property` records into MongoDB's `real_estate.property_interest` collection. The PostgreSQL `property_id` becomes MongoDB `_id`, maintaining a consistent identifier.

The script uses upserts to refresh property information while retaining buyer-generated comments and favourites. On 25 November, a repeat import matched all 18 existing documents without inserting duplicates. Property `1001` retained three comments, a 3.33 average rating and three favourites. This verifies that importing updated operational data does not erase engagement information.

### Flow 3 — Buyer Interest in MongoDB

S4 implemented buyer engagement operations through `app/pages/4_Buyer_Interest.py` and MongoDB scripts. Users can submit comments, ratings and favourites through Streamlit. These interactions update the corresponding property document using its existing `_id`, so buyer activity remains connected to the correct PostgreSQL property.

A deployed application test on 25 November used property `1018`. Its favourites increased from one to two, comments increased from zero to one, and its new rating was 5.0. The test comment and additional favourite were subsequently removed, with cleanup verified on 27 November. This confirms successful user interaction and database updates without leaving test data behind.

### Flow 4 — MongoDB to PostgreSQL Sync-back

S4 implemented `mongodb/07_sync_back.py` to transfer aggregated buyer-interest values from MongoDB back into `agency_listings.property_interest_summary`. The script is triggered manually and matches records through `property_id`. It writes comment counts, average ratings, favourite counts and synchronization timestamps without changing the original property or listing tables.

On 27 November, the live sync checked 18 MongoDB properties against 18 PostgreSQL properties, found no invalid property references and successfully synchronized 18 summary records. A subsequent PostgreSQL check confirmed property `1001` had three comments, a 3.33 average rating and three favourites. The transaction committed successfully.

### Flow 5 — PostgreSQL to pgvector

Mohammed Sami (S5) manages embedding generation using `vector/01_embed_properties.py`. The script reads property descriptions from `agency_listings.property` and stores their embeddings in `vector_store.property_embeddings`, linked by the original `property_id`.

The selected model is `gemini-embedding-001`, producing 1536-dimensional, L2-normalized vectors. S5 documented successful normalization checks for all 18 embeddings in Week 2, and the team recorded 18 stored rows on 25 November. The table includes an HNSW cosine index. Generation is manually triggered and avoids unnecessary re-embedding of unchanged descriptions.

### Flow 6 — Semantic Search and Relational Enrichment

S5 implemented semantic retrieval through `vector/semantic_search.py`, `vector/02_search.py` and the Streamlit Semantic Search page. A buyer submits a text query, which is converted into a normalized query embedding. pgvector ranks stored property embeddings by cosine distance, then PostgreSQL joins enrich matching property IDs with structured details, listing prices and agents.

In a documented local test on 17 November, the query **"3-bedroom near the beach with a garden"** returned property `1018` in Diyar Al Muharraq at 76.7% similarity, followed by property `1006` in Amwaj Islands at 71.5%. This demonstrates semantic retrieval with relational enrichment, although the recorded search screenshot was captured locally rather than on Streamlit Cloud.

### Flow 7 — Integrated Streamlit Cloud Platform

S5 coordinates deployment of the Streamlit application, which connects the four database roles through Home, Operational, Data Quality, Warehouse, Buyer Interest and Semantic Search pages. Each page reads the relevant data through its database connection, maintaining the identifiers used by the underlying pipelines.

On 24 November, S5 confirmed that Home and all five dashboard pages loaded on Streamlit Community Cloud after the Databricks secrets were configured. The Home Databricks check was green, and the earlier Warehouse configuration error was resolved. S4 separately verified the deployed Buyer Interest interaction on 25 November.

**Integration conclusion and limitations:** Together, these flows demonstrate operational ingestion, analytical refresh, buyer-interest updates, reverse synchronization and semantic retrieval. Evidence is recorded in `docs/integration_test.md` and the relevant team report notes. Some results rely on teammate execution records. The Flow 6 search was demonstrated locally, while Flow 7 confirms cloud page loading rather than complete testing of every dashboard interaction. Additional cloud screenshots remain necessary for the final report.

## 6.5 Buyer Interest Page

The Buyer Interest page (`app/pages/4_Buyer_Interest.py`) combines PostgreSQL property details with MongoDB Atlas engagement data. Users select a property to view its address, asking price, comments, average rating and favourite count.

**Favorite** and **Add Buyer Comment** controls update the MongoDB document linked by `property_id`.

In a deployed Streamlit Cloud test on 25 November 2026, property 1018 gained one favourite and one five-star comment. Test changes were removed, with cleanup verified on 27 November.

Database credentials are stored securely in Streamlit secrets.