# Report notes · S2 (Ahmed) · ETL: extraction and bronze layer

**Data path.** Databricks Free Edition restricts outbound internet, so two options were tested within a one-hour time-box: *pull* (Databricks reads Supabase directly over JDBC) and *push* (a Python script exports Parquet to a Unity Catalog volume). A TCP test from the serverless compute to the Supabase session pooler (IPv4, port 5432) succeeded, and a JDBC read of a scratch table landed 5 of 5 rows in bronze. Pull was chosen because it needs no intermediate files, volume uploads or extra tokens, and Sync now only has to trigger the Databricks job.

**Extraction.** Notebook `02_extract_bronze` reads all eight operational tables from both schemas (`agency_listings`, `franchise_office`) into the `real_estate.bronze` schema. Bronze is a faithful raw copy: no types are changed and no rows are filtered. Two lineage columns are added: `_source` (origin table) and `_ingested_at` (load time). Tables are named `<schema>__<table>` so both sources share one bronze schema without name clashes. Each run appends source and bronze row counts to `real_estate.bronze.etl_load_log`. The first full run matched on all tables (41 source rows = 41 bronze rows, 8/8).

**Refresh strategy.** Full reload on demand: each run overwrites the bronze tables. With small sample data this is cheap and always consistent with the source. It is triggered by the dashboard's Sync now button rather than a schedule, to stay inside the Free Edition compute quota.

**Security.** The database password is never stored in code or in the repository. It is entered at runtime, and a Databricks secret scope is planned for the automated job.

**Next: staging.** Cleansing rules follow the test cases agreed with S1: mixed price, date and Boolean text formats; cross-schema duplicate properties and agents (matched on normalised address plus city, bedrooms and area); duplicate viewing events; invalid durations; and missing values. Two columns per table are excluded with justification, including confidential notes for data minimisation.

**Screenshot:** `docs/img/s2_extract_log.png`. Caption: "Figure X: Extraction log, row counts per table, Supabase vs bronze."
