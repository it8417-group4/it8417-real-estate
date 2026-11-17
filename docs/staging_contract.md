# Staging contract (S2 → S3)

Owner: Ahmed (S2) · Confirms: Sama (S3) · Week 2, Task 1 · Proposed Tue 17 Nov 2026

**Status: PROPOSED, waiting for Sama's OK (due Wed 18 Nov).**
Change rule: after Sama's OK, the names in this contract and the canonical ID rule change only
with her confirmation (section 15).

Short names in this file: `staging.x` = `real_estate.staging.x`, `bronze.x` = `real_estate.bronze.x`.
Source column names are the real ones from `sql/01_agency_listings.sql` and `sql/02_franchise_office.sql`.

---

## 1. Where staging lives

| Item | Value |
|---|---|
| Catalog | `real_estate` (created by `databricks/00_setup_catalog.sql`) |
| Staging schema | `real_estate.staging` |
| Reads from | the 8 bronze tables `real_estate.bronze.<source_schema>__<table>`, e.g. `bronze.franchise_office__unit` |
| Never writes to | `real_estate.gold` (Sama's schema) |

| Table | One row per … | Refresh |
|---|---|---|
| `staging.stg_property` | real-world property, after cross-schema de-duplication | CREATE OR REPLACE every run |
| `staging.stg_agent` | real-world agent, after de-duplication (incl. name-only agents) | CREATE OR REPLACE every run |
| `staging.stg_viewing` | agency viewing or franchise showing (business duplicates removed) | CREATE OR REPLACE every run |
| `staging.map_property` | source property ID (`property_id` or `unit_id`) | CREATE OR REPLACE every run |
| `staging.map_agent` | source agent ID (`agent_id`, `realtor_id` or generated name-only ID) | CREATE OR REPLACE every run |
| `staging.excluded_columns` | dropped source column | CREATE OR REPLACE every run |
| `staging.etl_step_log` | run × step × table | append (history) |
| `staging.dq_checks` | run × check × table | append (history) |

## 2. Decisions

| # | Decision | Reason |
|---|---|---|
| D1 | **Canonical ID.** When a property or agent exists in both schemas, the `agency_listings` record survives and the franchise ID maps to it (e.g. unit 2001 → property 1001, realtor 201 → agent 101). A record found in one schema only keeps its own ID. | `agency_listings` is the normalised schema, and MongoDB (`_id` = `property_id`) and pgvector already use agency property IDs, so all four databases share one ID. |
| D2 | **Duplicates are found by rule** (section 3), never by hard-coded ID pairs. Ammar's planted list is only used to check the result (section 12). | A rule also catches rows added later (expanded seed, "add a viewing" form); a hard-coded list would silently miss them. |
| D3 | **Office marker:** column `source_office` with values `'agency'` / `'franchise'`. | Same values as Sama's `dim_office`, so gold joins without a translation. |
| D4 | **Full reload:** every `stg_*`, `map_*` and `excluded_columns` table is rebuilt with `CREATE OR REPLACE TABLE` on every run. No widget or other input is needed. | Matches the team decision (full reload on Sync now), makes the notebook idempotent (same input → same output) and lets the job run it unattended. |
| D5 | **Name-only agents** (a name in `unit.agent_name` that matches no agent or realtor) get `canonical_agent_id = 900000 + dense_rank()` over their normalised name. | They have no source ID. The 900000 block can never clash with real agent IDs (1xx / 2xx). See limitation in section 13. |
| D6 | **Business-duplicate agency viewings** (same listing, buyer, timestamp and measures, different `viewing_id`) are removed by rule; the lowest `viewing_id` survives. **Today `stg_viewing` = 57 rows, not 60** (expanded seed, 3 duplicate groups). | They are one real event typed in twice; keeping both would double-count it in `fact_viewing`. The grain stays one row per real viewing/showing. |
| D7 | `offered_price` and `price_at_viewing` stay **two separate columns**. | They mean different things: the buyer's offer (agency) vs the advertised price at the event (`docs/schema_design.md`, `docs/star_v0.md`). |
| D8 | `stg_viewing` has both `viewing_ts` (TIMESTAMP) and `viewing_date` (DATE). | Sama's `dim_date` joins on a DATE; the agency time of day is kept without inventing a time for franchise showings. |

## 3. Matching rules

### 3.1 Properties: agency `property` ↔ franchise `unit`

Normalised address of `property.address` and `unit.street_address`:

1. lower-case;
2. every character that is not a–z, 0–9 or a space becomes a space;
3. word synonyms: `rd` → `road`, `bldg` → `building`, `apt` → `flat`, `blk` → `block`, `st` → `street`;
4. repeated spaces collapsed, trimmed.

A unit and a property with the same normalised address are the same property.
Example: `Flat 4, Bldg 88, Juffair` and `apt 4 building 88 juffair` → `flat 4 building 88 juffair`.
If one record matches more than one record on the other side, the lowest agency `property_id`
wins and the case is counted in `dq_checks` (`ambiguous_match`).

### 3.2 Agents: agency `agent` ↔ franchise `realtor`

- Normalised name of `agent.full_name` / `realtor.realtor_name`: lower-case, punctuation removed,
  repeated spaces collapsed, trimmed.
- Normalised licence of `agent.license_number` / `realtor.license_id`: `upper(trim(...))`.
- **Match** when the normalised names are equal **and** the normalised licences are equal.
  If one of the two licences is missing, the name alone decides. Different licences mean different
  people, even with the same name.
- Example: `Sara Ali` / `TEST-RERA-0101` and ` SARA  ALI ` / `TEST-RERA-0101` → match.
- Email is not used: the same agent has a different email domain in each office
  (`…@agency.example.test` vs `…@franchise.example.test`).

### 3.3 The agent of a franchise unit (`unit.agent_name`, plain text, no FK)

The normalised `unit.agent_name` is looked up in `map_agent.match_key`, in this order:

1. a franchise realtor (`source_schema = 'franchise_office'`);
2. an agency agent (`source_schema = 'agency_listings'`);
3. otherwise it becomes a name-only agent (`source_schema = 'franchise_office.unit_agent_name'`, D5).

Today all 18 unit names match a realtor, so there are 0 name-only agents.

### 3.4 Business-duplicate viewings

- Two **agency** viewings are one event when all of these are equal (null-safe `<=>`, after
  cleansing): `listing_id`, normalised `buyer_name`, `viewing_ts`, `duration_minutes`, `offer_made`,
  `offered_price`. The lowest `viewing_id` is kept; removed rows are counted in `dq_checks`
  (`business_duplicate_viewing`) and in `etl_step_log` (step `dedup`).
- **Franchise** showings have a date only, so two showings on the same day cannot be proved to be
  one event. They are not removed; pairs with the same `unit_id`, `prospect_id`, date and measures
  are only counted (`possible_duplicate_showing`).
- An agency viewing and a franchise showing are never merged, even at the same canonical property:
  they are separate events in separate offices.

## 4. `staging.stg_property`

| Column | Type | Null | agency_listings source | franchise_office source | Rule |
|---|---|---|---|---|---|
| `canonical_property_id` | BIGINT | NO (PK) | `property.property_id` | `unit.unit_id` via `map_property` | D1: the agency ID when the unit is a duplicate |
| `source_office` | STRING | NO | `'agency'` | `'franchise'` | office of the surviving record |
| `in_both_offices` | BOOLEAN | NO | – | – | TRUE when a unit was merged into this property |
| `address` | STRING | NO | `property.address` | `unit.street_address` | trimmed; the survivor's text |
| `city` | STRING | NO | `property.city` | `unit.city` | trimmed |
| `property_type` | STRING | yes | `property.property_type` | `unit.property_type` | trimmed, initcap (`villa` → `Villa`) |
| `bedrooms` | INT | yes | `property.bedrooms` | `unit.bedrooms` | NULL kept |
| `area_sqm` | DECIMAL(10,2) | yes | `property.area_sqm` | `unit.area_sqm` | NULL kept |
| `asking_price` | DECIMAL(12,2) | yes | `listing.asking_price` of the current listing | `unit.asking_price` (TEXT, price rule in section 8) | current listing = `status = 'Active'` first, then latest `listed_at`, then highest `listing_id` |
| `construction_year` | INT | yes | `property.construction_year` | – (NULL) | agency only |

Merged property: agency values first; a NULL agency value is filled from the franchise unit.
`canonical_property_id` is also the surviving record's own source ID.
Not carried: `description` (long text, not analysed in the warehouse; semantic search uses pgvector).

## 5. `staging.stg_agent`

| Column | Type | Null | agency_listings source | franchise_office source | Rule |
|---|---|---|---|---|---|
| `canonical_agent_id` | BIGINT | NO (PK) | `agent.agent_id` | `realtor.realtor_id` via `map_agent`; name-only: 900000 + rank | D1, D5 |
| `source_office` | STRING | NO | `'agency'` | `'franchise'` | office of the surviving record; name-only agents are `'franchise'` |
| `name_only` | BOOLEAN | NO | FALSE | FALSE for realtors, TRUE for agents found only in `unit.agent_name` | |
| `in_both_offices` | BOOLEAN | NO | – | – | TRUE when a realtor was merged into this agent |
| `agent_name` | STRING | NO | `agent.full_name` | `realtor.realtor_name` / `unit.agent_name` | trimmed, repeated spaces collapsed, initcap (` SARA  ALI ` → `Sara Ali`) |
| `email` | STRING | yes | `agent.email` | `realtor.work_email` | trimmed, lower-case; NULL for name-only |
| `phone` | STRING | yes | `agent.phone` | `realtor.mobile` | trimmed; NULL kept |
| `office_name` | STRING | yes | `agent.office_code` | `realtor.branch_name` | trimmed, initcap (`SEEF` → `Seef`); NULL for name-only |
| `license_number` | STRING | yes | `agent.license_number` | `realtor.license_id` | `upper(trim())`; NULL for name-only |

Merged agent: agency values first; a NULL agency value is filled from the realtor.

## 6. `staging.stg_viewing`

Grain (fixed): one row per agency viewing or franchise showing. Key: (`source_office`, `source_id`).

| Column | Type | Null | agency_listings source | franchise_office source | Rule |
|---|---|---|---|---|---|
| `source_office` | STRING | NO | `'agency'` | `'franchise'` | D3 |
| `source_id` | BIGINT | NO | `viewing.viewing_id` | `showing.showing_id` | original event ID |
| `source_property_id` | BIGINT | NO | `listing.property_id` (via `viewing.listing_id`) | `showing.unit_id` | original ID, for traceability |
| `canonical_property_id` | BIGINT | NO | `map_property` (`'agency_listings'`, `listing.property_id`) | `map_property` (`'franchise_office'`, `showing.unit_id`) | → `stg_property` |
| `source_agent_id` | BIGINT | NO | `listing.agent_id` (via `viewing.listing_id`) | ID matched to `unit.agent_name` (section 3.3) | original ID, for traceability |
| `canonical_agent_id` | BIGINT | NO | `map_agent` (`'agency_listings'`, `listing.agent_id`) | `map_agent` on the normalised `unit.agent_name` (via `showing.unit_id`, section 3.3) | → `stg_agent` |
| `viewing_ts` | TIMESTAMP | yes | `viewing.viewing_date` (Bahrain local wall-clock, no time-zone shift) | NULL: `shown_at` has no time and none is invented | |
| `viewing_date` | DATE | yes* | date of `viewing.viewing_date` | `showing.shown_at` (TEXT, date rule in section 8) | *NULL only if unparseable, counted (0 today) |
| `buyer_name` | STRING | yes | `viewing.buyer_name` | `prospect.prospect_name` via `showing.prospect_id` | trimmed, spaces collapsed; NULL if `prospect_id` is NULL |
| `duration_minutes` | INT | yes | `viewing.duration_minutes` | `showing.duration_minutes` | ≤ 0 → NULL, counted |
| `offer_made` | BOOLEAN | yes | `viewing.offer_made` | `showing.offer_made` (TEXT, boolean rule) | NULL if source NULL or unrecognised (counted) |
| `offered_price` | DECIMAL(12,2) | yes | `viewing.offered_price` | NULL (no offer amount in franchise) | the buyer's offer |
| `price_at_viewing` | DECIMAL(12,2) | yes | `listing.asking_price` of the viewing's listing | `showing.price_at_viewing` | advertised price at the event |
| `viewing_status` | STRING | yes | `viewing.viewing_status` | `showing.showing_status` | trimmed, initcap |

Guarantees for gold:

- Every `canonical_property_id` exists in `stg_property` and every `canonical_agent_id` exists in
  `stg_agent`. A row that cannot be resolved is left out and counted (`unresolved_viewing`); it is
  never kept with a NULL key.
- **`fact_viewing` row count must equal `stg_viewing` row count: 57 today, not 60** (D6).
- Staging keeps the typed source values. Business rules on top (e.g. `offer_made` NULL when the
  status is not Completed, from `docs/star_v0.md`) belong to gold.

## 7. Mapping tables

Every source ID has exactly one row, including records that are not duplicates (they map to themselves).

**`staging.map_property`**: key (`source_schema`, `source_id`)

| Column | Type | Null | Meaning |
|---|---|---|---|
| `source_schema` | STRING | NO | `'agency_listings'` or `'franchise_office'` |
| `source_id` | BIGINT | NO | `property.property_id` or `unit.unit_id` |
| `canonical_property_id` | BIGINT | NO | → `stg_property` |
| `match_key` | STRING | NO | normalised address used for the match (section 3.1) |

**`staging.map_agent`**: key (`source_schema`, `source_id`)

| Column | Type | Null | Meaning |
|---|---|---|---|
| `source_schema` | STRING | NO | `'agency_listings'`, `'franchise_office'` or `'franchise_office.unit_agent_name'` (name-only) |
| `source_id` | BIGINT | NO | `agent.agent_id`, `realtor.realtor_id`, or the generated name-only ID |
| `canonical_agent_id` | BIGINT | NO | → `stg_agent` |
| `match_key` | STRING | NO | normalised name used for the match (section 3.2) |

`match_key` is one column more than the minimum: it shows why two IDs were merged and is the
lookup key for `unit.agent_name`.

## 8. Cleansing rules

The run never fails on bad data: parsing uses `try_cast` / `try_to_date`, a value that cannot be
parsed becomes NULL, and every NULL created by a rule is counted in `dq_checks`.

| Problem | Source column(s) | Rule | Counted as |
|---|---|---|---|
| Price stored as text | `unit.asking_price` | `upper(trim(x))`; empty → NULL; remove `BHD`, `BD`; keep only digits, `.`, `-`, `K` (drops commas, spaces, currency symbols); a trailing `K` means × 1000 (`85K` → 85000); `try_cast` to DECIMAL(12,2); ≤ 0 → NULL | `missing_price` (empty), `unparsed_price` (rest) |
| Mixed date formats | `showing.shown_at` | `trim`, then `coalesce(try_to_date(x,'yyyy-MM-dd'), try_to_date(x,'d/M/yyyy'), try_to_date(x,'d-M-yyyy'), try_to_date(x,'d MMM yyyy'))`. Day-first only, never month-first (Bahrain dates are day-first). | `unparsed_date` |
| Mixed booleans | `showing.offer_made` | `upper(trim(x))`: `Y`, `YES`, `TRUE`, `T`, `1` → TRUE; `N`, `NO`, `FALSE`, `F`, `0` → FALSE; NULL stays NULL | `unparsed_boolean` |
| Negative or zero duration | `viewing.duration_minutes`, `showing.duration_minutes` | ≤ 0 → NULL; NULL stays NULL | `invalid_duration` |
| Text noise | names, cities, types, statuses, emails, licences | trim; repeated spaces collapsed; names, types, statuses initcap; email lower-case; licence upper-case | – |
| Missing values | every nullable column | kept as NULL, never guessed. Only exception: a merged duplicate fills a NULL from the other schema. | `missing_price` |

Result on today's data (expanded seed): `'145,000'`, `'BHD 180000'`, `'bhd 120000'` and `'210K'` parse
to 145000.00, 180000.00, 120000.00 and 210000.00; `''` (units 2004, 2012, 2015) → NULL; all 30 `shown_at`
values parse (`2026-08-18`, `21/08/2026`, `24-08-2026`, `27 Aug 2026`); all 30 `offer_made` values parse;
durations −15, −13, −22, −28 (showings 3004, 3009, 3018, 3024) → NULL.

## 9. `staging.excluded_columns`

Columns: `source_table` STRING NOT NULL, `column_name` STRING NOT NULL, `reason` STRING NOT NULL.
16 rows (2 per source table), rebuilt every run. The droppable columns are the ones Ammar marked
in `docs/schema_design.md`.

| source_table | column_name | reason |
|---|---|---|
| agency_listings.agent | internal_notes | Free-text staff notes; no analytical use and may hold personal remarks (data minimisation). |
| agency_listings.agent | desk_extension | Internal phone extension; not an attribute of the agent dimension. |
| agency_listings.property | maintenance_notes | Internal maintenance text; not used by any measure or dimension. |
| agency_listings.property | internal_reference | Internal tracking code; `property_id` already identifies the property. |
| agency_listings.listing | commission_rate | Confidential commercial term; not needed for viewing analytics. |
| agency_listings.listing | marketing_notes | Free-text marketing instructions; cannot be analysed. |
| agency_listings.viewing | staff_comment | Free-text staff comment; not a measure and may hold personal remarks. |
| agency_listings.viewing | internal_followup_code | Internal workflow code; no analytical meaning. |
| franchise_office.realtor | private_memo | Private staff notes; data minimisation. |
| franchise_office.realtor | desk_location | Office seating detail; not needed for analysis. |
| franchise_office.unit | mls_internal_code | Internal listing code; `unit_id` already identifies the unit. |
| franchise_office.unit | owner_private_notes | Confidential owner notes; data minimisation. |
| franchise_office.prospect | staff_private_memo | Private staff notes about a buyer; personal data not needed. |
| franchise_office.prospect | desk_callback_note | Internal callback instruction; operational only. |
| franchise_office.showing | internal_route_code | Internal scheduling code; no analytical meaning. |
| franchise_office.showing | staff_private_notes | Private staff comments; not a measure. |

## 10. Log tables

### `staging.etl_step_log` (append)

| Column | Type | Null | Meaning |
|---|---|---|---|
| `run_id` | STRING | NO | Databricks job run ID (`{{job.run_id}}`) when the job runs it; a generated UUID for a manual run. Same value for bronze and staging in one job run. |
| `run_ts` | TIMESTAMP | NO | start time of the notebook run |
| `step` | STRING | NO | `bronze_load`, `typing`, `cleansing`, `dedup`, `reconciliation` |
| `table_name` | STRING | NO | table the step produced, e.g. `bronze.franchise_office__unit`, `staging.stg_property` |
| `rows_in` | BIGINT | NO | rows read by the step |
| `rows_out` | BIGINT | NO | rows written by the step |
| `note` | STRING | yes | short generated text, e.g. `3 cross-schema duplicates merged` |

| Step | Written by | rows_in → rows_out | Today |
|---|---|---|---|
| `bronze_load` | bronze notebook, one row per source table | Supabase rows → bronze rows | 159 → 159 |
| `typing` | staging notebook | bronze rows → typed rows; never drops rows (bad values become NULL) | equal |
| `cleansing` | staging notebook | typed rows → cleansed rows; never drops rows | equal |
| `dedup` | staging notebook | both schemas together → after duplicate removal | property 36 → 30, agent 30 → 26, viewing 60 → 57 |
| `reconciliation` | staging notebook | de-duplicated rows → rows written with canonical IDs | equal unless a row is unresolved |

`bronze.etl_load_log` (Week 1) stays as it is. From Week 2 the bronze notebook also writes its
counts to `etl_step_log`, so one table shows the whole run.

### `staging.dq_checks` (append)

| Column | Type | Null | Meaning |
|---|---|---|---|
| `check_name` | STRING | NO | one of the names below |
| `table_name` | STRING | NO | table the check ran on |
| `failed_rows` | BIGINT | NO | rows that failed; 0 = passed |
| `run_ts` | TIMESTAMP | NO | same value as the staging rows of this run in `etl_step_log` |

Every check writes a row on every run, also when `failed_rows = 0`, so the Data Quality page can show "passed".

| check_name | Runs on | Fails when |
|---|---|---|
| `orphan_viewing_listing` | `bronze.agency_listings__viewing` | `viewing.listing_id` not in `listing` |
| `orphan_listing_property` | `bronze.agency_listings__listing` | `listing.property_id` not in `property` |
| `orphan_listing_agent` | `bronze.agency_listings__listing` | `listing.agent_id` not in `agent` |
| `orphan_showing_unit` | `bronze.franchise_office__showing` | `showing.unit_id` not in `unit` |
| `orphan_showing_prospect` | `bronze.franchise_office__showing` | `showing.prospect_id` not NULL and not in `prospect` |
| `duplicate_pk` | each of the 8 bronze tables | two rows share a primary-key value |
| `missing_price` / `unparsed_price` | `staging.stg_property` | section 8 |
| `unparsed_date` / `unparsed_boolean` / `invalid_duration` | `staging.stg_viewing` | section 8 |
| `business_duplicate_viewing` | `staging.stg_viewing` | rows removed by section 3.4 |
| `possible_duplicate_showing` | `staging.stg_viewing` | same-day franchise pairs (kept, only counted) |
| `ambiguous_match` | `staging.map_property`, `staging.map_agent` | a record matched more than one record on the other side |
| `id_clash` | `staging.map_property`, `staging.map_agent` | one canonical ID used by two different real-world records |
| `unresolved_viewing` | `staging.stg_viewing` | rows left out because property or agent could not be resolved |

The bronze-only test rows agreed with Ammar (orphan showing 3999 → unit 9999, an identical-PK
duplicate) live in a separate S2 test table, never in the real bronze tables, so Supabase and
bronze counts keep matching. Their check results are written with that table's name.

## 11. Notebooks and job

| Job task | Owner | Repo path (exported source) | Workspace path | Writes to |
|---|---|---|---|---|
| `bronze` | Ahmed (S2) | `databricks/02_extract_bronze.py` | `/Users/it8417.group4@gmail.com/02_extract_bronze` | `real_estate.bronze.*`, `staging.etl_step_log` |
| `staging` | Ahmed (S2) | `databricks/02_staging.py` | `/Users/it8417.group4@gmail.com/02_staging` | `real_estate.staging.*` |
| `gold` | Sama (S3) | `databricks/03_gold_star.py` | Sama | `real_estate.gold.*` |

- **Task order: bronze → staging → gold.** Each task depends on the previous one succeeding, so gold
  is never built from a half-loaded bronze or staging.
- Both S2 files start with `02` (bronze kept its Week 1 name). The job's task dependencies decide
  the run order, not the file numbers.
- Suggested job settings (Sama owns the job): task keys `bronze`, `staging`, `gold`; serverless
  compute; task parameter `run_id` = `{{job.run_id}}` on `bronze` and `staging`.

**Preconditions before the job can run:**

1. **Secret scope done (Ahmed, Task 2).** Bronze reads the Supabase password with
   `dbutils.secrets.get`; the one-time password box is removed. Scope and key names (not values)
   go in `docs/data_path.md`.
2. Neither S2 notebook needs input: no widget without a default, no cell that only works in the UI.
3. Staging notebook pushed and runnable (due Thu 19 Nov).

## 12. Counts today (expanded seed, 159 rows, verified 18 Nov 2026)

| Object | Rows in | Rows out | Why |
|---|---|---|---|
| bronze (8 tables) | 159 | 159 | expanded seed (`sql/03_seed_expand.sql`), 8/8 tables match |
| `stg_property` | 36 (18 property + 18 unit) | 30 | 6 units have the same normalised address as an agency property |
| `stg_agent` | 30 (15 agent + 15 realtor) | 26 | 4 realtors have the same normalised name and licence as an agent; 0 name-only |
| `stg_viewing` | 60 (30 viewing + 30 showing) | **57** | 3 business-duplicate agency viewings removed; 0 orphans or unresolved events |
| `map_property` | – | 36 | every `property_id` and `unit_id` |
| `map_agent` | – | 30 | every `agent_id` and `realtor_id` |
| `excluded_columns` | – | 16 | 2 per source table |

Check against Ammar's planted list (used only to verify, never in code): properties 1001↔2001,
1002↔2002, 1003↔2003, 1006↔2006, 1007↔2007, 1008↔2008; agents 101↔201, 102↔202, 106↔206, 107↔207;
viewings 4001/4002, 4007/4008, 4010/4011 (lowest kept). Controls that must stay separate: property 1009
vs unit 2009 (villa 41 vs 42) and agent 115 vs realtor 215 (same name, different licence). The rules
found exactly these: no more, no fewer. A second run gave identical tables (same row counts and content
hash). On the Week 1 5-row seed the same rules gave 7 / 8 / 10.

When the seed changes again, the counts change; the rules and names do not.

## 13. Limitations

- Name-only agent IDs (900000 + rank) can shift when new unit-only names appear. Acceptable because
  full reload rebuilds gold every run and no other database stores agent IDs.
- Address matching only covers case, punctuation and the listed abbreviations. A typo or another
  abbreviation gives a missed duplicate, not a wrong merge.
- Canonical IDs assume the source ID ranges do not overlap (properties 1xxx / units 2xxx,
  agents 1xx / realtors 2xx). An overlap is counted (`id_clash`), not hidden.
- Agency `price_at_viewing` comes from `listing.asking_price`, which is the listing's current price,
  not a snapshot taken at the viewing.
- Franchise showings have a date only: `viewing_ts` is NULL for them and same-day duplicates can only
  be flagged, not proved.

## 14. TBC

- Secret scope and key names (Task 2), to be added to `docs/data_path.md`.

## 15. Change rule

After Sama (S3) confirms this contract, the table names, column names, step and check names,
notebook paths and the canonical ID rule change only with her confirmation (one OK in the group
chat), logged in `docs/decisions.md`. Cleansing details that change no name and no type stay S2's
decision.

Confirmed by Sama (S3): ☐ · date: ________
