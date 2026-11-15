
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