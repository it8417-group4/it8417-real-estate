# IT8417 — Week 1 Team Coordination Report

**Project:** Real Estate Listings  
**Coordinator:** Mohammed (S4)  
**Report updated:** 15 November 2026

## 1. Team Progress Summary

### S1 — Ammar: PostgreSQL Database
**Status:** Completed

- Created the `agency_listings` and `franchise_office` schemas in Supabase.
- Created 8 tables with 41 sample records.
- Provided SQL scripts and schema documentation.
- Database design reviewed and approved by S4 and S5.

### S2 — Ahmed: Databricks ETL
**Status:** Completed

- Configured the Databricks workspace and catalog.
- Extracted all 8 PostgreSQL tables into the Bronze layer.
- Verified that the 41 source records matched the extracted records.
- Documented the extraction process.

### S3 — Sama: Sync Now and Star Schema
**Status:** Week 1 tasks completed (reported)

- Implemented and tested the Sync Now feature through Streamlit and Databricks.
- Reported successful execution in approximately 13–14 seconds.
- Completed `docs/star_v0.md` and provided schema feedback to Ammar.
- Reported commit: `1e5ed3f`.
- Additional Sync Now polling update pending GitHub push due to a merge conflict.

### S4 — Mohammed: MongoDB Integration
**Status:** Completed and verified

- Configured MongoDB Atlas.
- Designed the `property_interest` and `inspection_reports` collections.
- Implemented PostgreSQL-to-MongoDB import.
- Imported 5 properties successfully.
- Verified idempotency: second import inserted 0 duplicates.
- Pushed documentation and import script to GitHub.

**GitHub commits:**
- `8a13066` — MongoDB document design
- `a54c002` — PostgreSQL-to-MongoDB import

### S5 — Mohammed Sami: pgvector and Platform
**Status:** Initial work completed; further testing required

- Set up repository structure and Streamlit application.
- Completed a local embedding model comparison.
- Selected `gemini-embedding-001` with 1536 dimensions.
- Added pgvector spike code and a Supabase connection check.
- Reported GitHub commits, including `3795c22`, `5029f26`, and `887b04c`.

**Pending:**
- Confirm pgvector database test results.
- Verify live Streamlit connection.
- Complete embedding storage and semantic search functionality.

## 2. Issues and Blockers

- S1, S2 and S4: No outstanding blockers reported.
- S3: No Week 1 blockers reported; a later GitHub update requires merge-conflict resolution.
- S5: Local pgvector test needs the `SUPABASE_POOLER_URL` environment setting.

## 3. Next Actions

1. Verify S3's additional GitHub commit when pushed.
2. S5 to configure the connection URL and rerun the pgvector test.
3. Continue the remaining warehouse, vector search and platform integration work.
4. Maintain coordination and document further progress.

## 4. Conclusion

All five members have provided progress updates. The PostgreSQL foundation, Bronze extraction, MongoDB integration, and initial Sync Now functionality have been completed or demonstrated. Remaining testing and integration work has been identified for follow-up.

**Report prepared by:** S4 — Mohammed