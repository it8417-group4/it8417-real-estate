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

**Figure 1 — Flow 2 Import**

![Flow 2](../img/s4_flow2_import.png)

**Figure 2 — Flow 3 Extensions**

![Flow 3](../img/s4_flow3_extensions.png)

**Figure 3 — CRUD Operations**

![CRUD](../img/s4_crud.png)

**Figure 4 — Aggregations**

![Aggregations](../img/s4_aggregations.png)

**Figure 5 — Indexing**

![Indexes](../img/s4_indexes.png)

**Figure 6 — Buyer Interest Dashboard**

![Dashboard](../img/s4_buyer_interest_cloud.png)

**Figure 7 — Flow 4 Sync-back**

![Supabase](../img/s4_flow4_supabase.png)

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