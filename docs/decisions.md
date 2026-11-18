
# IT8417 — Project Decision Log

| Date | Who | Decision | Reason | Affects |
|---|---|---|---|---|
| 2026-11-15 | Team | Use Supabase Session Pooler | Supports IPv4 connections | S1, S2, S4, S5 |
| 2026-11-15 | Team | Databricks uses PULL via JDBC | Databricks retrieves data from Supabase | S1, S2, S3 |
| 2026-11-15 | Team | Use full reload when Sync Now runs | Simple refresh strategy for small datasets | S2, S3 |
| 2026-11-15 | Team | One fact_viewing row per viewing/showing | Consistent warehouse grain | S2, S3 |
| 2026-11-15 | Team | MongoDB _id equals PostgreSQL property_id | Preserves original property IDs | S1, S4, S5 |
| 2026-11-15 | Team | Use gemini-embedding-001, 1536 dimensions | Agreed embedding configuration | S5 |
| 2026-11-15 | S4 | Tutor clarification received | Tutor confirmed the project arrangements | All members |
| 2026-11-17 | Ahmed (S2) | Staging contract proposed (docs/staging_contract.md): stg_property, stg_agent, stg_viewing, map_property, map_agent in real_estate.staging; cross-schema duplicates found by rule (normalised address; normalised name + licence) and the agency_listings ID survives; source_office = agency/franchise; full reload; stg_viewing = 57 rows on the 159-row expanded seed (3 business-duplicate viewings removed), verified 18 Nov: stg_property 30, stg_agent 26. Awaiting Sama OK | agency_listings is the normalised schema and MongoDB (_id = property_id) and pgvector already use agency property IDs, so all four databases share one ID; a rule also works on new rows | Sama (S3) |
| 2026-11-17 | S5 (Mohammed Sami) | Allow 0.0.0.0/0 in MongoDB Atlas Network Access | Streamlit Cloud uses dynamic outbound IP addresses, causing connection failures. Database authentication is still required. | S4, S5 |
| 2026-11-17 | Ammar (S1) | Expand the eight operational tables additively to 159 fixture rows using a separate transactional script; retain all Week 1 rows, IDs, columns and constraints; assert six property pairs and four name-plus-licence agent pairs in a read-only verifier | Meet the Tue 17 seed BLOCKER without changing shared contracts or S2 matching logic; PK collisions abort instead of overwriting existing work; local validation passes, Supabase application remains pending | S1; S2 staging tests; S4 import; S5 embeddings |
| 2026-11-18 | Ahmed (S2) | Supabase password moved to Databricks secret scope real_estate/supabase_password; bronze reads it with dbutils.secrets.get | No secrets in notebooks or repo; bronze can run unattended as the first job task | Sama (S3) |
| 2026-11-18 | Ammar (S1) | Proposed Flow 4 target [agency_listings.property_interest_summary](sync_back_target.md) with property_id (BIGINT PK/FK), comment_count and favorites_count (BIGINT), avg_rating (nullable NUMERIC), and synced_at (TIMESTAMPTZ). Deployed and upsert verified in Supabase. Column confirmation from Mohammed Mahmood (S4) pending. | Reuse the agency property ID and store one refreshable summary per property. | Mohammed Mahmood (S4), Ammar (S1) |
