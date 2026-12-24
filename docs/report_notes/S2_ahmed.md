# Report notes · S2 (Ahmed) · ETL pipeline documentation

Report section 3 · Week 1 and Week 2 · updated 19 Nov 2026. Table, column, step and check names follow
[docs/staging_contract.md](../staging_contract.md). Counts come from the reference run: job `sama_sync_now`,
run 1053638527435998, 23 Nov 2026 20:18 UTC (see [Reference run](#reference-run-23-nov-job-sama_sync_now)).
They are identical to the 18 Nov manual run `manual-f469bcc7-7e90-4d79-ba31-e05ad18e37c5`.

## Week 1 recap (30 Oct 2026)

Databricks **pulls** both Supabase schemas over JDBC through the session pooler (IPv4), so no files, uploads or
extra tokens are needed ([data path](../data_path.md)). `databricks/02_extract_bronze.py` copies all 8 operational
tables unchanged into `real_estate.bronze` as `<schema>__<table>`, plus two lineage columns (`_source`,
`_ingested_at`). First run: 41 source rows = 41 bronze rows (8/8 tables), with the counts appended to
`bronze.etl_load_log` (Figure S2-0: [s2_extract_log.png](../img/s2_extract_log.png), "Extraction log, row counts
per table, Supabase vs bronze").

- **Pull vs push.** Free Edition restricts outbound internet, so both options were tested in a one-hour time-box:
  *pull* (JDBC read from Supabase) and *push* (a script exports Parquet to a Unity Catalog volume). A TCP test from
  serverless compute to the session pooler (port 5432) succeeded and a JDBC read of a scratch table landed 5 of 5
  rows. Pull was chosen: no intermediate files, volume uploads or extra tokens, and Sync now only triggers the job.
- **Bronze is a faithful raw copy:** no types changed, no rows filtered. The `<schema>__<table>` names let both
  sources share one bronze schema without name clashes.
- **On demand, not scheduled:** each run overwrites bronze; it is triggered by Sync now rather than a schedule to
  stay inside the Free Edition compute quota.

## Week 2 (16–22 Nov 2026)

### Extract and refresh

- **Secret scope.** Bronze reads the password with `dbutils.secrets.get("real_estate", "supabase_password")`
  (Databricks-backed scope `real_estate`, key `supabase_password`; key names only, the value is never in code,
  notebook output or the repo). The password box is gone, so the notebook can run unattended as the first job task.
- **Refresh = full reload on demand** (team decision). Bronze tables are overwritten and every staging table is
  rebuilt with `CREATE OR REPLACE TABLE`, so the same source always gives the same result. Sync now will run one
  job, bronze → staging → gold (Sama's job, not built yet); bronze and staging share one `run_id`
  (`{{job.run_id}}` in the job, `manual-<uuid>` by hand). Only the two log tables append, so they keep the history.
- **Expanded seed:** 159 source rows = 159 bronze rows, 8/8 tables.

### Cleansing rules (steps `typing` and `cleansing`)

A value that cannot be parsed becomes NULL instead of failing the run (`try_cast`, `try_to_date`); no row is dropped.

| Problem | Source column | Rule | Result (159-row seed) |
|---|---|---|---|
| Price stored as text | `unit.asking_price` | upper-case, trim; remove `BHD`/`BD`, commas, spaces; trailing `K` = × 1000; cast to DECIMAL(12,2); ≤ 0 → NULL | `'92,000'` → 92000.00, `'bhd 120000'` → 120000.00, `'135k'` → 135000.00, `'68K'` → 68000.00 |
| Mixed date formats | `showing.shown_at` | first match of `yyyy-MM-dd`, `d/M/yyyy`, `d-M-yyyy`, `d MMM yyyy` (day-first only, never month-first) | 30 of 30 parsed to DATE |
| Mixed booleans | `showing.offer_made` | `Y/YES/TRUE/T/1` → TRUE, `N/NO/FALSE/F/0` → FALSE, anything else → NULL | 8 spellings, 30 of 30 parsed |
| Negative duration | `viewing` / `showing.duration_minutes` | ≤ 0 → NULL, row kept | 4 showings (3004, 3009, 3018, 3024) |
| Blanks and missing values | every nullable column | blank text → NULL; never guessed. Only exception: a merged duplicate fills a NULL from the other office | 3 blank unit prices (2004, 2012, 2015) → NULL; 6 missing durations stay NULL |
| Text noise | names, cities, types, statuses, e-mail, licence | trim, collapse spaces; initcap names/types/statuses; lower-case e-mail; upper-case licence | `' SARA  ALI '` → `Sara Ali` |

### Excluded columns (`staging.excluded_columns`, 16 rows)

Two columns per source table are not carried into staging. Dropping free text, internal codes and confidential
notes keeps personal data out of the warehouse (data minimisation) and leaves only attributes that a measure or
dimension uses.

| Source table | Column | Reason |
|---|---|---|
| agency_listings.agent | internal_notes | Free-text staff notes; no analytical use and may hold personal remarks (data minimisation). |
| agency_listings.agent | desk_extension | Internal phone extension; not an attribute of the agent dimension. |
| agency_listings.property | maintenance_notes | Internal maintenance text; not used by any measure or dimension. |
| agency_listings.property | internal_reference | Internal tracking code; property_id already identifies the property. |
| agency_listings.listing | commission_rate | Confidential commercial term; not needed for viewing analytics. |
| agency_listings.listing | marketing_notes | Free-text marketing instructions; cannot be analysed. |
| agency_listings.viewing | staff_comment | Free-text staff comment; not a measure and may hold personal remarks. |
| agency_listings.viewing | internal_followup_code | Internal workflow code; no analytical meaning. |
| franchise_office.realtor | private_memo | Private staff notes; data minimisation. |
| franchise_office.realtor | desk_location | Office seating detail; not needed for analysis. |
| franchise_office.unit | mls_internal_code | Internal listing code; unit_id already identifies the unit. |
| franchise_office.unit | owner_private_notes | Confidential owner notes; data minimisation. |
| franchise_office.prospect | staff_private_memo | Private staff notes about a buyer; personal data not needed. |
| franchise_office.prospect | desk_callback_note | Internal callback instruction; operational only. |
| franchise_office.showing | internal_route_code | Internal scheduling code; no analytical meaning. |
| franchise_office.showing | staff_private_notes | Private staff comments; not a measure. |

### Reconciliation mapping (steps `dedup` and `reconciliation`)

| Sources | Staging table | Match rule (a rule, never hard-coded ID pairs) |
|---|---|---|
| agency `property` + franchise `unit` | `stg_property` | same normalised address: lower-case, punctuation → space, `rd` → road, `bldg` → building, `apt` → flat, `blk` → block, `st` → street, spaces collapsed |
| agency `agent` + franchise `realtor` + `unit.agent_name` | `stg_agent` | same normalised name **and** same licence (the name alone decides only if a licence is missing); `unit.agent_name` is looked up as realtor → agent → name-only agent (`900000 + rank`, 0 today) |
| agency `viewing` + franchise `showing` | `stg_viewing`, with `source_office` = agency / franchise | agency viewings with the same listing, buyer, time, duration, offer and price are one event: the lowest `viewing_id` survives. Showings have a date only and are never removed |

- **Canonical ID:** when a record exists in both offices, the `agency_listings` ID survives (unit 2001 → property
  1001, realtor 201 → agent 101). It is the same ID that MongoDB (`_id`) and pgvector use. `map_property` (36 rows)
  and `map_agent` (30 rows) hold every source ID → canonical ID with its `match_key`, so franchise showings still
  reach the surviving property and agent.
- **Checked against Ammar's planted list** (used only to verify): units 2001, 2002, 2003, 2006, 2007, 2008 and
  realtors 201, 202, 206, 207 merged; viewings 4002, 4008, 4011 removed; the controls property 1009 vs unit 2009 and
  agent 115 vs realtor 215 stayed separate. Every `stg_viewing` row points at an existing `stg_property` and
  `stg_agent` row (0 missing, 0 NULL keys).

### Before/after counts (`staging.etl_step_log`)

| Step | Table(s) | Rows in → out | Why the count changes |
|---|---|---|---|
| `bronze_load` | 8 bronze tables | 159 → 159 | Supabase = bronze on all 8 tables |
| `typing` | 8 source tables | 159 → 159 | 3 text columns get real types; bad values become NULL |
| `cleansing` | 8 source tables | 159 → 159 | rules above; no row dropped |
| `dedup` | `stg_property` | 36 → 30 | 18 properties + 18 units; 6 cross-schema duplicates merged |
| `dedup` | `stg_agent` | 30 → 26 | 15 agents + 15 realtors; 4 merged, 0 name-only agents |
| `dedup` | `stg_viewing` | 60 → 57 | 30 viewings + 30 showings; 3 business-duplicate viewings removed |
| `reconciliation` | `stg_property`, `stg_agent`, `stg_viewing` | 30 → 30, 26 → 26, 57 → 57 | every row resolved to canonical IDs, 0 left out |

Gold's `fact_viewing` must therefore have 57 rows. A repeat run gave identical tables; on the Week 1 5-row seed the
same rules gave 7 / 8 / 10.

### Data quality checks (`staging.dq_checks`)

14 checks run on every run and write a row even when they find nothing (`failed_rows = 0` means passed).
Latest run: **14 passed, 0 failed**.

| Check | Runs on | Fails when |
|---|---|---|
| `duplicate_pk` (× 8) | each bronze table | two rows share a primary key |
| `orphan_viewing_listing` | `bronze.agency_listings__viewing` | the listing does not exist |
| `orphan_listing_property`, `orphan_listing_agent` | `bronze.agency_listings__listing` | the property / agent does not exist |
| `orphan_showing_unit`, `orphan_showing_prospect` | `bronze.franchise_office__showing` | the unit / prospect (when not NULL) does not exist |
| `unresolved_viewing` | `staging.stg_viewing` | an event got no canonical property or agent and was left out |

These are results on the real source data. Planned next: the controlled negative test (orphan showing 3999 → unit
9999 and an identical-PK duplicate, in a separate S2 test table so Supabase and bronze counts keep matching) and
the cleansing counters listed in contract section 10 (`missing_price`, `unparsed_price`, `unparsed_date`,
`unparsed_boolean`, `invalid_duration`, `possible_duplicate_showing`, `ambiguous_match`, `id_clash`).

### Limitations (contract section 13)

- Name-only agent IDs (`900000 + rank`) can shift when new unit-only names appear; acceptable because the full
  reload rebuilds gold every run and no other database stores agent IDs.
- Address matching covers only case, punctuation and five abbreviations: a typo gives a missed duplicate, not a
  wrong merge.
- Canonical IDs assume the source ID ranges do not overlap (properties 1xxx / units 2xxx, agents 1xx / realtors 2xx).
- Agency `price_at_viewing` is the listing's current asking price, not a snapshot taken at the viewing.
- Franchise showings have a date only: `viewing_ts` is NULL for them and same-day duplicates cannot be proved.
- The contract was **confirmed** by Sama (S3) on 22 Nov 2026.

### Figures

![Figure S2-1a: home 1006 in the staging layer](img/S2_2026-12-25_fig31a_layers.png)

![Figure S2-1b: rows removed and data quality tests](img/S2_2026-12-25_fig31b_data_quality.png)

**Figure S2-1.** Data Quality page (`app/pages/2_Data_Quality.py`) on the cloud URL, captured 23 Dec 2026, read
live from the Databricks SQL warehouse (run of 23 Dec 2026 16:36 UTC): (a) home 1006 in bronze, staging and gold,
(b) the rows that leave at each step, 14 of 14 checks passed and all 8 bronze tables equal to Supabase. The first version of the page (19 Nov) is in the git history.

![Figure S2-2: etl_step_log](img/S2_2026-11-19_etl_step_log.png)

**Figure S2-2.** `staging.etl_step_log` for run `manual-f469bcc7…` (Data Quality page, section 1, full-screen
view): 30 rows, one per step and table.

### Files and commits

`databricks/02_extract_bronze.py` (`95fec9e`, `37330ab`) · `databricks/02_staging.py` (`5fe696b`, `37330ab`) ·
`docs/staging_contract.md` (`bad0819`, `22d94a6`) · `docs/data_path.md` (`95fec9e`) ·
`app/pages/2_Data_Quality.py` (`c8c4ca6`).

**Next dependency:** Sama (S3) confirms the contract and adds the bronze and staging notebooks to the job
(bronze → staging → gold, task parameter `run_id = {{job.run_id}}`).

## Reference run (23 Nov, job sama_sync_now)

These counts go unchanged into Table 3 of the report. Job `sama_sync_now`, run **1053638527435998**, 23 Nov 2026
20:18–20:22 UTC, bronze → staging → gold all SUCCESS. The job does not pass the task parameter
`run_id = {{job.run_id}}` yet, so the log tables record this run as `manual-1ddabedb-90c0-4d97-8412-3f24ef3f4886`
(matched by time: bronze 20:18:48 UTC, staging 20:20:40 UTC).

| Source table | Supabase | Bronze |
|---|---|---|
| agency_listings.agent | 15 | 15 |
| agency_listings.listing | 18 | 18 |
| agency_listings.property | 18 | 18 |
| agency_listings.viewing | 30 | 30 |
| franchise_office.prospect | 15 | 15 |
| franchise_office.realtor | 15 | 15 |
| franchise_office.showing | 30 | 30 |
| franchise_office.unit | 18 | 18 |
| **Total** | **159** | **159** (8/8 match) |

| Step | Table(s) | Rows in → out |
|---|---|---|
| `bronze_load` | 8 bronze tables | 159 → 159 |
| `typing` | 8 source tables | 159 → 159 |
| `cleansing` | 8 source tables | 159 → 159 |
| `dedup` | `stg_property` / `stg_agent` / `stg_viewing` | 36 → 30 / 30 → 26 / 60 → 57 |
| `reconciliation` | `stg_property` / `stg_agent` / `stg_viewing` | 30 → 30 / 26 → 26 / 57 → 57 |

- **Staging tables:** `stg_property` 30, `stg_agent` 26, `stg_viewing` 57; `map_property` 36, `map_agent` 30;
  `excluded_columns` 16.
- **Checks (`staging.dq_checks`):** 14 run, 0 failed (8 × `duplicate_pk`, 5 orphan checks, `unresolved_viewing`).
- **Compared with the 18 Nov run (`manual-f469bcc7…`):** no difference in any of the 30 step rows or the counts
  above. No viewings had been added through the "Add a viewing" form yet (agency viewings still 30).
