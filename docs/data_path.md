# Supabase → Databricks data path

Owner: Ahmed (S2) · Week 1, Task 2 · Tested Fri 30 Oct 2026

## Decision

**Pull.** Databricks reads both Supabase schemas directly over JDBC through the
Supabase **session pooler**. The push fallback (Python → Parquet → Unity Catalog volume)
is not needed.

## What was tested

| Step | Test | Result |
|---|---|---|
| 1 | TCP connection from Databricks serverless to `aws-0-eu-north-1.pooler.supabase.com:5432` | OPEN |
| 2 | JDBC read of `s2_scratch.test_property` (scratch table, 5 rows) | 5 rows read |
| 3 | Write to `real_estate.bronze.test_property` and count again | `source=5 bronze=5 match=True` |

Notebook: `databricks/01_pull_spike.py`. Run time about 42 s on the serverless 2X-Small.
Time used out of the 1-hour time-box: about 20 minutes.

### Re-run on the real operational tables (30 Oct 2026, 03:25)

After Ammar (S1) loaded both schemas, `databricks/02_extract_bronze.py` pulled all
8 tables into bronze. Row counts are appended to `real_estate.bronze.etl_load_log`.

| Source table | Bronze table | Source rows | Bronze rows | Match |
|---|---|---|---|---|
| agency_listings.agent | bronze.agency_listings__agent | 5 | 5 | ✅ |
| agency_listings.property | bronze.agency_listings__property | 5 | 5 | ✅ |
| agency_listings.listing | bronze.agency_listings__listing | 5 | 5 | ✅ |
| agency_listings.viewing | bronze.agency_listings__viewing | 6 | 6 | ✅ |
| franchise_office.realtor | bronze.franchise_office__realtor | 5 | 5 | ✅ |
| franchise_office.unit | bronze.franchise_office__unit | 5 | 5 | ✅ |
| franchise_office.prospect | bronze.franchise_office__prospect | 5 | 5 | ✅ |
| franchise_office.showing | bronze.franchise_office__showing | 5 | 5 | ✅ |
| **Total** | | **41** | **41** | **8/8** |

Runtime 2 min 8 s. Bronze table names use `<schema>__<table>` so both source schemas
can live in one bronze schema without name clashes.

## Why pull

- **It works on Free Edition.** The outbound restriction did not block the pooler host.
- **Fewer moving parts.** No Parquet files, no volume upload, no Databricks token needed
  on the extract side. Bronze is filled in one notebook step.
- **Simpler Sync now.** The Streamlit button only has to trigger the Databricks job
  (Jobs API "run now") and show the row counts before and after. No local extract step.
- **Session pooler, not direct connection.** The direct connection is IPv6-only; the
  session pooler works over IPv4 (team decision).

## Connection details (no secrets)

| Item | Value |
|---|---|
| JDBC URL | `jdbc:postgresql://aws-0-eu-north-1.pooler.supabase.com:5432/postgres?sslmode=require` |
| User | `postgres.<project-ref>` (session pooler format) |
| Password | Group vault. Never in code, the repo or this chat. |

## Refreshing strategy (brief section 2: "documented refreshing strategy")

- **Full reload on demand.** Each run reads every source table and overwrites its bronze
  table (`mode("overwrite")`). The sample data is small (5–20 rows per table), so a full
  reload is cheap and always consistent with the source.
- **Trigger:** the "Sync now" button on the dashboard runs the Databricks job
  (bronze → staging → gold). There is no fixed schedule, so the daily compute quota is
  only used when someone syncs.
- **Lineage:** every bronze row gets `_source` (schema.table) and `_ingested_at`
  (load time). A log table will record row counts per step (bronze → staging → gold).

## Open items

1. **Password for the job.** In the spike, the password was typed into a one-time notebook
   input box and removed afterwards. For the Sync now job it must come from a Databricks
   secret scope (`dbutils.secrets.get`). Set this up before Week 3.
2. **Remove the scratch objects.** The extract now uses Ammar's real tables, so
   `s2_scratch` in Supabase and `real_estate.bronze.test_property` in Databricks can be dropped.
3. **Bronze-only tests (agreed with S1).** Orphan showing 3999 (unit 9999) and an
   identical-PK duplicate row go in a separate test table, not in the real bronze tables,
   so Supabase vs bronze row counts keep matching.
