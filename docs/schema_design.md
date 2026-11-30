
# IT8417 — Operational Database Schema Design
**Scenario:** Appendix H — Real Estate Listings  
**Owner:** Ammar (S1)

## 1. Schema: agency_listings
A normalized relational schema for managing property listings, agents, and buyer viewings.

### Table 1: agent

**Purpose:** Stores information about real estate agents.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| agent_id | BIGINT | Primary Key (PK) |
| full_name | TEXT | NOT NULL |
| email | TEXT | UNIQUE |
| phone | TEXT | Agent contact number |
| office_code | TEXT | Agent's office identifier |
| license_number | TEXT | Agent licence |
| internal_notes | TEXT | DROP in ETL |
| desk_extension | TEXT | DROP in ETL |

**Relationships:** One agent can manage many listings (1:N).

**ETL exclusions:**
- `internal_notes`: Internal staff information, unnecessary for analytics.
- `desk_extension`: Office contact detail, unnecessary for analytics.


### Table 2: property

**Purpose:** Stores property information and descriptions.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| property_id | BIGINT | Primary Key (PK) |
| address | TEXT | NOT NULL |
| city | TEXT | NOT NULL |
| property_type | TEXT | Apartment, villa, etc. |
| bedrooms | INTEGER | Number of bedrooms |
| area_sqm | NUMERIC(10,2) | Property area |
| description | TEXT | NOT NULL; 2–4 sentences per sample |
| construction_year | INTEGER | Year built |
| maintenance_notes | TEXT | DROP in ETL |
| internal_reference | TEXT | DROP in ETL |

**Relationships:**
One property can have multiple listings (1:N).
property_id will be preserved for MongoDB and pgvector integration.

**ETL exclusions:**
- `maintenance_notes`: Internal maintenance details.
- `internal_reference`: Internal tracking code.


### Table 3: listing

**Purpose:** Connects properties to agents and stores listing details.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| listing_id | BIGINT | Primary Key (PK) |
| property_id | BIGINT | FK → property.property_id, NOT NULL |
| agent_id | BIGINT | FK → agent.agent_id, NOT NULL |
| asking_price | NUMERIC(12,2) | NOT NULL; property asking price |
| listed_at | DATE | Listing creation date |
| status | TEXT | Active, Sold, Withdrawn |
| commission_rate | NUMERIC(5,2) | DROP in ETL |
| marketing_notes | TEXT | DROP in ETL |

**Relationships:**
- One property can have multiple listings (1:N).
- One agent can manage multiple listings (1:N).
- Each listing belongs to one property and one agent.

**ETL exclusions:**
- `commission_rate`: Internal commission information not needed for viewing analytics.
- `marketing_notes`: Marketing instructions not needed in the warehouse.

  
### Table 4: viewing

**Purpose:** Records property viewing appointments and outcomes.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| viewing_id | BIGINT | Primary Key (PK) |
| listing_id | BIGINT | FK → listing.listing_id, NOT NULL |
| buyer_name | TEXT | NOT NULL |
| viewing_date | TIMESTAMP | NOT NULL |
| duration_minutes | INTEGER | Viewing duration |
| offer_made | BOOLEAN | Whether the buyer made an offer |
| offered_price | NUMERIC(12,2) | Nullable; buyer's offer amount |
| viewing_status | TEXT | Scheduled, Completed, Cancelled |
| staff_comment | TEXT | DROP in ETL |
| internal_followup_code | TEXT | DROP in ETL |

**Relationships:**
- One listing can have multiple viewings (1:N).
- Each viewing belongs to one listing.
- Each viewing represents one event for the warehouse fact table.

**ETL exclusions:**
- `staff_comment`: Internal comments not needed for analytics.
- `internal_followup_code`: Internal tracking information not needed for analytics.

**Fact measures:**
- `duration_minutes`: Measures viewing duration.
- `offer_made`: Indicates whether an offer occurred.
- `offered_price`: Records the offered amount, when available.


## 2. Schema: franchise_office

A deliberately different, less normalized schema for a franchise real estate office.

### Table 5: realtor

**Purpose:** Stores franchise real estate agent information.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| realtor_id | BIGINT | Primary Key (PK) |
| realtor_name | TEXT | NOT NULL |
| work_email | TEXT | UNIQUE |
| mobile | TEXT | Contact number |
| branch_name | TEXT | Franchise branch |
| license_id | TEXT | Realtor licence number |
| private_memo | TEXT | DROP in ETL |
| desk_location | TEXT | DROP in ETL |

**Relationships:**
- Realtor information is stored separately.
- The unit table will store agent_name as plain TEXT without a foreign key to realtor.
- Realtor names will later be reconciled with agents from agency_listings during ETL.

**ETL exclusions:**
- `private_memo`: Internal staff notes.
- `desk_location`: Office seating information not needed for analytics.


### Table 6: unit

**Purpose:** Stores franchise properties, prices, and agent names in a less normalized structure.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| unit_id | BIGINT | Primary Key (PK) |
| street_address | TEXT | NOT NULL |
| city | TEXT | NOT NULL |
| property_type | TEXT | Apartment, Villa, etc. |
| bedrooms | INTEGER | Number of bedrooms |
| area_sqm | NUMERIC(10,2) | Property area |
| asking_price | TEXT | NOT NULL; raw prices with mixed formats |
| agent_name | TEXT | NOT NULL; no FK to realtor |
| description | TEXT | NOT NULL; 2–4 descriptive sentences per sample |
| unit_status | TEXT | Available, Sold, Withdrawn |
| mls_internal_code | TEXT | DROP in ETL |
| owner_private_notes | TEXT | DROP in ETL |

**Relationships:**
- One unit can have multiple showings (1:N).
- agent_name is stored directly as TEXT without a foreign key to realtor.
- The same real-world property may appear in agency_listings.property under a different ID or address format.

**ETL exclusions:**
- `mls_internal_code`: Internal listing code.
- `owner_private_notes`: Confidential owner notes not needed for analytics.


### Table 7: showing

**Purpose:** Records property showings at the franchise office.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| showing_id | BIGINT | Primary Key (PK) |
| unit_id | BIGINT | FK → unit.unit_id, NOT NULL |
| prospect_id | BIGINT | FK → prospect.prospect_id |
| shown_at | TEXT | NOT NULL; raw dates in mixed formats for ETL |
| duration_minutes | INTEGER | Showing duration |
| offer_made | TEXT | Raw values: Y, yes, 1, TRUE; normalize in ETL |
| price_at_viewing | NUMERIC(12,2) | Property price at showing time |
| showing_status | TEXT | Scheduled, Completed, Cancelled |
| internal_route_code | TEXT | DROP in ETL |
| staff_private_notes | TEXT | DROP in ETL |

**Relationships:**
- One unit can have multiple showings (1:N).
- One prospect can attend multiple showings (1:N).
- Showing links directly to unit, without a listing table.

**ETL exclusions:**
- `internal_route_code`: Internal scheduling code.
- `staff_private_notes`: Private staff comments.

**Fact measures:**
- `duration_minutes`: Measures showing duration.
- `offer_made`: Indicates whether an offer occurred.
- `price_at_viewing`: Records the property's price at the time of showing.


### Table 8: prospect

**Purpose:** Stores information about potential property buyers.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| prospect_id | BIGINT | Primary Key (PK) |
| prospect_name | TEXT | NOT NULL |
| email | TEXT | Contact email |
| phone | TEXT | Contact number |
| preferred_area | TEXT | Preferred property location |
| max_budget | NUMERIC(12,2) | Maximum buying budget |
| lead_status | TEXT | New, Interested, Inactive |
| staff_private_memo | TEXT | DROP in ETL |
| desk_callback_note | TEXT | DROP in ETL |

**Relationships:**
- One prospect can attend multiple showings (1:N).
- showing.prospect_id references prospect.prospect_id.
- A showing belongs to one prospect when the prospect is known.

**ETL exclusions:**
- `staff_private_memo`: Internal staff information.
- `desk_callback_note`: Internal callback instructions not needed for analytics.

## 3. Cross-Schema Integration and Data Quality Plan

### Duplicate Property Records
The same physical property may exist in both schemas with different IDs and address formats.

Example:
- agency_listings.property: "Flat 12, Building 3, Road 101, Manama"
- franchise_office.unit: "Apt 12, Bldg 3, Rd 101, Manama"

These records should be identified and reconciled during ETL.

### Duplicate Agent Records
The same agent may appear in both systems:
- agency_listings.agent: "Fatima Ali"
- franchise_office.realtor: "F. Ali"

Names alone are insufficient to confirm a match. Licence details should be checked.

### Planned Dirty Data
Test data will intentionally include:
1. Inconsistent address abbreviations.
2. Missing optional phone numbers.
3. Different property type formats (Villa / villa).
4. Duplicate properties across schemas.
5. Missing optional bedroom counts.

### Warehouse Integration
Both operational schemas will feed into Databricks.

The ETL will:
- Standardize names, addresses, and data types.
- Identify and remove confirmed duplicates.
- Exclude two designated source columns per table.
- Reconcile property and agent records.
- Support fact_viewing and the shared dimensions.

### Integration IDs
- `agency_listings.property.property_id` uses BIGINT.
- `franchise_office.unit.unit_id` uses BIGINT.
- Original source IDs must be preserved.
- The canonical property ID and MongoDB _id mapping must be agreed with S4 before importing data.

### Sample Data Requirements
- Each table will receive at least 5 sample rows.
- Property descriptions will contain 2–4 descriptive sentences.
- Both viewing and showing contain measurable data for analytics.


## 4. Planned ETL Test Records

### Cross-Schema Property Duplicates

The following are fictional test records to be inserted during Task 3.

| agency property_id | franchise unit_id | Agency Address | Franchise Address |
|---|---|---|---|
| 1001 | 2001 | Bldg 12, Road 3801, Seef | building 12 road 3801 seef |
| 1002 | 2002 | Flat 4, Bldg 88, Juffair | apt 4 building 88 juffair |
| 1003 | 2003 | Villa 7, Road 402, Saar | villa 7 rd 402 saar |

**Expected ETL:** Identify these three pairs as the same physical properties despite formatting differences and source IDs. Preserve source IDs for traceability.


### Cross-Schema Agent Duplicates

The following fictional records will be inserted during Task 3.

| agency agent_id | franchise realtor_id | agent.full_name | realtor.realtor_name | unit.agent_name |
|---|---|---|---|---|
| 101 | 201 | Sara Ali | SARA  ALI | sara ali |
| 102 | 202 | Omar Hassan | OMAR  HASSAN | Omar Hassan |

**Expected ETL:**
- Trim leading/trailing whitespace.
- Normalize repeated spaces and letter casing.
- Match agents using normalized names and verified licence details.
- Preserve original IDs for traceability.
- Avoid merging different people based on names alone.

**Planned references:**
- unit 2001 uses "sara ali".
- unit 2002 uses "Omar Hassan".


### Dirty Data: Mixed Price Formats

The following values will be inserted into franchise_office.unit during Task 3.

| unit_id | Raw asking_price (TEXT) | Expected Cleaned Price |
|---|---|---|
| 2001 | 85000 | 85000.00 |
| 2002 | 85,000 | 85000.00 |
| 2003 | BHD 85000 | 85000.00 |
| 2004 | Empty string ('') | NULL |
| 2005 | 95000 | 95000.00 |

**Expected ETL:**
- Remove currency prefixes and thousands separators.
- Convert valid prices to NUMERIC(12,2).
- Convert empty strings to NULL and log missing prices.
- Preserve the original raw values in the bronze layer.

**Note:** Empty strings are permitted by a TEXT NOT NULL column but must be treated as missing values during cleaning.


### Dirty Data: Mixed Date Formats

The following values will be inserted into franchise_office.showing during Task 3.

| showing_id | Raw shown_at (TEXT) | Expected Cleaned Date |
|---|---|---|
| 3001 | 2026-10-30 | 2026-10-30 |
| 3002 | 30/10/2026 | 2026-10-30 |
| 3003 | 2026-10-31 | 2026-10-31 |
| 3004 | 31/10/2026 | 2026-10-31 |
| 3005 | 2026-11-01 | 2026-11-01 |

**Expected ETL:**
- Recognize ISO (YYYY-MM-DD) and DD/MM/YYYY formats.
- Convert both formats into a consistent DATE type.
- Preserve original strings in the bronze layer.
- Log invalid or unrecognized dates.


### Dirty Data: Inconsistent Boolean Values

The following values will be inserted into franchise_office.showing during Task 3.

| showing_id | Raw offer_made (TEXT) | Expected Boolean |
|---|---|---|
| 3001 | Y | TRUE |
| 3002 | yes | TRUE |
| 3003 | 1 | TRUE |
| 3004 | TRUE | TRUE |
| 3005 | N | FALSE |

**Expected ETL:**
- Convert Y, yes, 1, TRUE to BOOLEAN TRUE.
- Convert N, no, 0, FALSE to BOOLEAN FALSE.
- Handle case differences and surrounding spaces.
- Preserve original values in bronze.
- Log unrecognized values.


### Dirty Data: Duplicate Viewing Events

The following records will be inserted into agency_listings.viewing during Task 3.

| viewing_id | listing_id | buyer_name | viewing_date | duration_minutes |
|---|---|---|---|---|
| 4001 | 501 | Ali Ahmed | 2026-10-30 14:00 | 30 |
| 4002 | 501 | Ali Ahmed | 2026-10-30 14:00 | 30 |

Both records will have identical business values, including offer and status fields, but different primary keys.

**Expected ETL:**
- Detect potential duplicate viewing events using business columns.
- Remove confirmed duplicates from the analytical output.
- Preserve original records and IDs in the operational source.
- Log before/after row counts.

**Note:** Exact duplicates with identical primary keys are prohibited by PostgreSQL. Any exact raw-row duplication test must be handled separately in the bronze layer.


### Dirty Data: Invalid Viewing Duration

The following record will be inserted during Task 3.

| Schema | Table | Record ID | duration_minutes |
|---|---|---|---|
| franchise_office | showing | 3004 | -15 |

**Problem:**
A negative viewing duration is invalid.

**Expected ETL:**
- Detect negative or zero durations.
- Flag the invalid record in the data quality log.
- Convert the invalid duration to NULL in staging.
- Preserve the original value in bronze.

**Note:** The operational table will not have a positive-duration CHECK constraint during this test, so the invalid value can be inserted deliberately.


### Dirty Data: Orphan Record Test

| Table | showing_id | unit_id | Problem |
|---|---|---|---|
| franchise_office.showing | 3999 | 9999 | unit_id 9999 does not exist |

**Test approach:**
- Do NOT insert this orphan into operational PostgreSQL.
- Keep the foreign key constraint enabled.
- S2 (Ahmed) will create this test record in a separate Bronze test dataset.
- ETL must detect and report the missing property reference.
- The orphan must not silently enter the final fact table.

**Ownership:** S2 handles this Bronze-only test. S1 preserves operational database integrity.


### Dirty Data: Missing Value (NULL)

| Schema | Table | Record ID | Column | Value |
|---|---|---|---|---|
| franchise_office | unit | 2005 | area_sqm | NULL |

**Problem:**
The property area is missing.

**Expected ETL:**
- Detect the missing area_sqm value.
- Record it in the data quality log.
- Preserve NULL unless an approved cleaning rule provides a justified replacement.
- Keep the original source value in Bronze.

**Note:** area_sqm is nullable in the operational schema.

## 5. Task 3 implementation decisions (30 October 2026)

The implemented scripts are `sql/01_agency_listings.sql` and
`sql/02_franchise_office.sql`. The first creates agent, property, listing, viewing;
the second creates realtor, unit, prospect, showing in dependency order. Both use
transactions and preserve existing rows. Reruns insert missing fixture IDs only;
different values at a fixture ID or incompatible column/key definitions cause a
transaction failure for explicit review. They are seed scripts, not automatic
migrations: CHECK changes and future design changes require reviewed migrations.

PKs are explicit BIGINT source IDs. The five FKs are listing-to-property,
listing-to-agent, viewing-to-listing, showing-to-unit, and nullable
showing-to-prospect. Each FK has a supporting index and RESTRICT deletion.
Email uniqueness applies separately to agent and realtor. Additional checks reject
blank required names/addresses/descriptions, nonpositive typed prices/areas,
negative bedroom counts, invalid statuses, and inconsistent agency offer amounts.
Optional fields remain nullable. Only franchise showing deliberately accepts the
planned negative duration; raw price/date/offer TEXT retains the planned formats.

Appendix H's normalization difference is retained: franchise unit holds price and
agent_name directly, showing has no listing equivalent, and realtor is standalone
with no invented FK from unit. Two extra internal columns remain in every table
for S2 to exclude downstream. The ERD is generated from the SQL table definitions;
`sql/03_verify_operational.sql` reports actual catalog columns and relationships.

All sample people, contacts, licences and addresses are fictional teaching data.
There are five rows in each table, with six agency viewings to cover all five
listings while retaining duplicate business events 4001/4002. Descriptions have
three sentences. The fixtures simulate events through 1 November; Completed
statuses in that simulated timeline are not claims of real visits.

### Downstream contract

- Preserve source identity as schema, table and original PK. The three documented
  property pairs and two matching TEST licence pairs are evidence for later
  reconciliation, not cross-schema FKs or a completed canonical mapping.
- `viewing_date` is a local Bahrain wall-clock TIMESTAMP (UTC+03). Franchise
  `shown_at` fixtures have date precision only. Keep event IDs; same-day showings
  are not automatically duplicates and no exact time should be invented.
- Agency `offered_price` is the buyer's offer amount. Franchise `price_at_viewing`
  is an advertised-price snapshot, not an offer amount. The empty current price
  on unit 2004 can coexist with showing 3004's historical price snapshot.
- The seed has one listing per agency property. S4 must agree a price-selection
  rule before importing properties with multiple listings, and confirm the
  canonical/source ID mapping with S2. S5 can join the preserved agency property
  IDs and descriptions to embeddings. No MongoDB, warehouse or vector objects
  are created by Task 3.
- Ahmed retains ownership of Bronze-only orphan 3999/unit 9999 and identical-PK
  raw-row tests. Neither is inserted into operational PostgreSQL.

### Documentation corrections

Removed stray `ن` / `نسخ` fragments and blank lines that broke the unit/showing
Markdown tables, removed an empty bullet, and qualified the integration ID paths.
No planned source columns or test IDs were removed. The current user request's
data-preserving rerun requirement supersedes historical drop/create guidance in
the work package. Verification evidence and handoff notes are recorded in
`docs/task3_validation.md`.

## 6. Week 2 Task 1: seed expansion (17 November 2026)

Owner: Ammar (S1). Scope: the BLOCKER due Tue 17 in the Week 2 Work Package,
pages 3-4 and 7. Sections 1-5 above retain the Week 1 history. This section
describes the expanded fixture, verified locally; it does not claim a Supabase
load or a completed Databricks run. See `docs/week2_seed_validation.md` for status.

Run `sql/03_seed_expand.sql` after the two original schema scripts and then run
`sql/03_verify_operational.sql`. On the existing 41-row source database, only the
expansion script is needed before verification. The expansion uses temporary
fixture tables, `ON CONFLICT (primary_key) DO NOTHING` and null-safe full-row
collision checks in one transaction. It never updates or deletes source rows.
All existing IDs, columns, types, constraints, FK indexes and exclusion columns
remain unchanged. Different data at a reserved new ID aborts the whole expansion.

### Row counts and reserved new IDs

| Source table | Week 1 | Added | Expanded fixture | New IDs |
|---|---:|---:|---:|---|
| agency_listings.agent | 5 | 10 | 15 | 106-115 |
| agency_listings.property | 5 | 13 | 18 | 1006-1018 |
| agency_listings.listing | 5 | 13 | 18 | 506-518 |
| agency_listings.viewing | 6 | 24 | 30 | 4007-4030 |
| franchise_office.realtor | 5 | 10 | 15 | 206-215 |
| franchise_office.unit | 5 | 13 | 18 | 2006-2018 |
| franchise_office.prospect | 5 | 10 | 15 | 606-615 |
| franchise_office.showing | 5 | 25 | 30 | 3006-3030 |
| **Total** | **41** | **118** | **159** | |

There is one listing per agency property. New listings start on 1 August 2026;
their events occur after that date. Agency viewings span August-November, with
no Completed event after 17 November. Franchise dates also span August-November.
All 36 property/unit descriptions contain three sentences; all 18 agency
descriptions are distinct and contrast beach, garden, bedroom, city and parking
features. Contacts use `.test` domains, dummy phone numbers and TEST licences.

### Planted dirty data

Counts below refer to the entire expanded fixture, including the unchanged
Week 1 cases. Categories can overlap; they must not be summed as excluded rows.
The verify script prints the actual count and a pass/fail result for every row.
Each dirty type has at least three occurrences; property pairs exceed five.
Raw values stay dirty in PostgreSQL and are only cleaned downstream by S2.

| Case / verify suffix after `dirty.` | Source column / evidence | Expected count | Expected staging treatment |
|---|---|---:|---|
| price.comma | unit.asking_price, e.g. `145,000` | 4 | Remove commas and parse decimal |
| price.currency | unit.asking_price, e.g. `BHD 180000` / `bhd 120000` | 5 | Remove currency prefix and parse decimal |
| price.k_suffix | unit.asking_price: `210K`, `135k`, `68K` | 3 | Multiply parsed value by 1000 |
| price.empty | units 2004, 2012, 2015 retain `''` | 3 | NULL; count missing price |
| date.iso | showing.shown_at, `YYYY-MM-DD` | 10 | Parse date, retain source text in bronze |
| date.day_slash | showing.shown_at, `DD/MM/YYYY` | 8 | Day-first date |
| date.day_dash | showing.shown_at, `DD-MM-YYYY` | 6 | Day-first date |
| date.day_month_name | showing.shown_at, `DD Mon YYYY` | 6 | Parse English month abbreviation |
| boolean.Y | showing.offer_made = `Y` | 4 | TRUE |
| boolean.YES | showing.offer_made = `yes` | 4 | TRUE |
| boolean.1 | showing.offer_made = `1` | 4 | TRUE |
| boolean.TRUE | showing.offer_made = `TRUE` | 4 | TRUE |
| boolean.N | showing.offer_made = `N` | 4 | FALSE |
| boolean.NO | showing.offer_made = `no` | 3 | FALSE |
| boolean.0 | showing.offer_made = `0` | 3 | FALSE |
| boolean.FALSE | showing.offer_made = `FALSE` | 4 | FALSE |
| duration.negative | showings 3004, 3009, 3018, 3024 | 4 | NULL; count invalid duration |
| missing.agency_phone | agents 105, 110, 114 | 3 | Preserve NULL |
| missing.franchise_mobile | realtors 204, 210, 214 | 3 | Preserve NULL |
| missing.prospect_phone | prospects 604, 610, 614 | 3 | Preserve NULL |
| missing.agency_bedrooms | properties 1005, 1012, 1016 | 3 | Preserve NULL |
| missing.franchise_bedrooms | units 2012, 2016, 2018 | 3 | Preserve NULL |
| missing.franchise_area | units 2005, 2011, 2015 | 3 | Preserve NULL |
| missing.agency_duration | viewings 4005, 4006, 4016 | 3 | Preserve NULL |
| missing.franchise_duration | showings 3005, 3012, 3020 | 3 | Preserve NULL |
| text.lowercase_property_type | unit.property_type, e.g. `apartment`, `villa` | 11 | Standardize case |
| text.realtor_case_spacing | realtor.realtor_name, including padded/upper/lower names | 5 | Trim, collapse spaces, standardize case |
| duplicate.property_pairs | Address pairs in the manifest below | 6 pairs | Reconcile by normalized address |
| duplicate.agent_pairs_with_licence | Name plus identical TEST licence, below | 4 pairs | Reconcile by name AND licence |
| duplicate.agency_event_groups | 4001/4002, 4007/4008, 4010/4011 | 3 groups / 3 excess rows | Lowest event ID survives in staging only |

Plain numeric TEXT prices also occur three times. All boolean/date encodings and
the `K` suffix are explicitly supported by `docs/staging_contract.md` section 8.
Negative durations are planted only in franchise showing, whose existing schema
permits them; the agency positive-duration CHECK is retained and tested.
Missing advertised prices do not erase the independent historical
`showing.price_at_viewing` snapshot. That snapshot is never a buyer offer amount.

### Cross-schema duplicate manifest

These are source test expectations, not hard-coded canonical mappings. No seed
or verification statement writes a staging table or removes source duplicates.

| Agency property | Franchise unit | Address evidence |
|---:|---:|---|
| 1001 | 2001 | Existing Bldg/building, punctuation and case variant |
| 1002 | 2002 | Existing Flat/apt and Bldg/building variant |
| 1003 | 2003 | Existing Road/rd and case variant |
| 1006 | 2006 | Flat 9 / APT 9, Bldg/building, Road/rd, spacing and case |
| 1007 | 2007 | Villa 21, Road/rd, spacing and case |
| 1008 | 2008 | Bldg/building, Street/st, Block/blk and case |

The new pairs agree on city, property type, bedrooms and area, as well as the
physical address. The read-only verifier independently derives address keys
using the published synonyms and asserts exactly these six pairs and no
ambiguous or extra matches.

| Agency agent | Franchise realtor | Normalized name | Identical licence |
|---:|---:|---|---|
| 101 | 201 | sara ali | TEST-RERA-0101 |
| 102 | 202 | omar hassan | TEST-RERA-0102 |
| 106 | 206 | hamad nasser | TEST-RERA-0106 |
| 107 | 207 | layla faris | TEST-RERA-0107 |

False-positive controls: property 1009 is villa 41 and unit 2009 is villa 42 on
Road 1208, so they must remain distinct. Agent 115 and realtor 215 both normalize
to `hassan nabil` but have licences `TEST-RERA-0115` and `TEST-RERA-0215`; they
must remain distinct. All 18 unit agent names resolve unambiguously to franchise
realtors, respecting the existing plain-text design without inventing an FK.

### Downstream expectations and handoff

If Ahmed's published rules are applied to this fixture, the expected outputs
are 30 distinct properties, 26 distinct agents, 36 property-map rows and
30 agent-map rows. Three excess agency business events leave 27 agency events;
the 30 separate franchise showings give an expected 57 staged events. These are
source-derived expectations, not a claim that staging or gold ran. S2 and S3
must recalculate and demonstrate their actual mappings and fact counts after
the new source rows are loaded. Their algorithms and contract remain untouched.

The report outline, sync-back target, Operational page, pipeline diagram and
end-of-week report are separate assignments and are outside this 17 November
change. Posting verified Supabase counts to the group remains pending; no team
message has been sent by this work.

## 7. Week 2 Task 2: CRUD scripts and views (22 November 2026)

Owner: Ammar (S1). Scope: Week 2 Work Package, page 4, Task 2 "CRUD scripts and
2 non-trivial views". Definition of done: the scripts run top to bottom without
errors and leave row counts unchanged; at least 2 views exist in Supabase, each
using joins plus aggregation (or a subquery or window function).

| File | What it does |
|---|---|
| `sql/04_crud_agency.sql` | INSERT, SELECT, UPDATE and DELETE on `agent`, `property`, `listing` and `viewing` |
| `sql/05_crud_franchise.sql` | INSERT, SELECT, UPDATE and DELETE on `realtor`, `unit`, `prospect` and `showing` |
| `sql/06_views.sql` | `agency_listings.v_listing_activity` (21 Nov) and `agency_listings.v_monthly_viewing_comparison` (22 Nov) |

### CRUD scripts

Both scripts work the same way, so the seed data can never change:

1. `BEGIN ISOLATION LEVEL REPEATABLE READ`: one transaction with one snapshot, so
   a teammate's insert made at the same moment cannot disturb the count checks.
2. Baseline: the row counts go into a temporary table (`crud_baseline`, dropped
   with the transaction). The script stops if a real row already uses a demo ID.
3. Create: one row per table, parents first, because of the foreign keys. The
   demo IDs are agency 9101 / 9001 / 9501 / 9401-9402 and franchise 9201 / 9002 /
   9601 / 9301-9302. The seed uses none of them, and every demo row says DEMO.
4. Read: a join plus aggregation on the new rows. Agency: listing, property and
   agent, with viewings and offers counted. Franchise: unit and showings. The realtor
   is found only by matching the text in `unit.agent_name`, because that schema
   has no foreign key there.
5. Update: the scheduled viewing/showing is completed with an offer, the listing
   or unit is sold, and the prospect becomes Interested.
6. Constraints still apply. A `DO` block tries an update that breaks a CHECK
   (`viewing_offer_consistent`, `showing_status_valid`) and expects the error.
   A second block tries to delete a parent that still has children and expects
   the `ON DELETE RESTRICT` error. PostgreSQL 17 (Supabase) reports it as
   `foreign_key_violation`, PostgreSQL 18 as `restrict_violation`; both are
   accepted.
7. Delete: children before parents, then a check that every count equals the
   baseline again.
8. `ROLLBACK`, then a final `SELECT` that shows the real row counts and
   `demo_rows_left = 0`.

Every step has a `DO` check that raises an error with a clear message if the
result is not exactly as expected. A failed check stops the script, and
PostgreSQL discards the whole transaction. In the Supabase SQL Editor, only the
last result (the after-ROLLBACK table) is shown. `psql -f` prints every step.
The editor warns that the script has destructive operations and creates a table
without RLS. **Run without RLS** is the right answer: the deletes touch only demo
rows inside the rolled-back transaction, and `crud_baseline` is a temporary table.

### Views

Both views use `security_invoker = true` and get no grants: whoever queries a
view needs SELECT on its base tables, so a view never exposes more than the
tables do. Contact details and internal notes are left out.

**`agency_listings.v_listing_activity`** (unchanged since 21 Nov, shown on the
Operational page). One row per listing: `listing JOIN property JOIN agent LEFT
JOIN viewing`, then `GROUP BY` with `count`, `count(*) FILTER (WHERE offer_made)`
and `max`. The LEFT JOIN keeps listings that have no viewings.

**`agency_listings.v_monthly_viewing_comparison`** (cross-schema). One row per
calendar month, with columns:

- `agency_viewings` and `franchise_showings`, and `volume_gap` (agency minus franchise)
- offers on each side
- distinct properties viewed and distinct units shown
- running totals on each side

How it works:

- `agency_month` (CTE): `viewing JOIN listing` aggregated per
  `date_trunc('month', viewing_date)`. The listing gives the property ID.
- `franchise_showing` (CTE with a subquery): reads the TEXT columns of `showing`
  without changing them. The date rules are the day-first rules of S2's staging
  contract (section 8):
  - `YYYY-MM-DD` is kept as it is.
  - `DD/MM/YYYY` and `DD-MM-YYYY` are reordered to `YYYY-MM-DD`.
  - `DD Mon YYYY` is read by its month name.
  - `pg_input_is_valid()` turns any other text into NULL instead of an error.
  - `Y`, `YES`, `TRUE`, `T` and `1` count as an offer.
- `franchise_month` (CTE): aggregates the franchise showings per month.
- `FULL OUTER JOIN` on the month keeps a month that only one office has.
  `coalesce(..., 0)` fills the missing side.
- `sum(...) OVER (ORDER BY month)` is a window function that gives the running
  totals.

The counts are raw source events. The three agency business duplicates
(4001/4002, 4007/4008, 4010/4011) are counted here; only S2's staging layer
removes them. A franchise date that cannot be read would appear in a row with an
empty month, so no showing is silently lost.

Result on the current data (159 source rows, 22 Nov 2026):

| Month | Agency viewings | Franchise showings | Gap | Agency offers | Franchise offers | Properties viewed | Units shown | Running agency | Running franchise |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-08 | 5 | 5 | 0 | 4 | 5 | 3 | 5 | 5 | 5 |
| 2026-09 | 7 | 10 | -3 | 2 | 7 | 7 | 10 | 12 | 15 |
| 2026-10 | 12 | 14 | -2 | 7 | 4 | 11 | 14 | 24 | 29 |
| 2026-11 | 6 | 1 | 5 | 1 | 0 | 6 | 1 | 30 | 30 |

### Verification

Local tests used a PGlite replica built from `sql/01`, `02`, `03_seed_expand`
and `07`. Its eight table fingerprints are identical to production, and 28/28
checks passed:

- `06_views.sql` runs twice.
- The file's `v_listing_activity` gives the same `pg_get_viewdef` hash as production.
- Both views sum to the source tables. `v_listing_activity` matches a
  correlated-subquery oracle, and the monthly view matches an independent
  `to_date()` oracle.
- The monthly view gives the same result under four DateStyle settings, and
  impossible dates (`31/02/2026`, `garbage`) give a NULL month, not an error.
- Each CRUD script runs twice with all eight fingerprints unchanged.
- The demo-ID guard and the step checks really fire.
- `sql/03_verify_operational.sql` gives the same result as before Task 2.

The verifier's one existing failure, `schema.agency_table_count` (observed 5,
expected 4), dates from 18 November: `property_interest_summary` (Flow 4) is a
fifth base table in `agency_listings`. Views are not base tables, so Task 2 does
not change that check.

Production (Supabase SQL Editor, 22 Nov 2026, 00:03-00:17 Bahrain time). Each
script was pasted only after its SHA-256 matched the repo file:

- Both CRUD scripts finished without error. After ROLLBACK the counts were agent
  15, property 18, listing 18, viewing 30, realtor 15, unit 18, prospect 15 and
  showing 30, with `demo_rows_left = 0` everywhere. The first run of the agency
  script stopped at the expected-FK-error block, because PostgreSQL 17 reports a
  RESTRICT violation as 23503. Nothing was kept, and the block now accepts both codes.
- Only the new view was created. `v_listing_activity` was not re-run, and its
  definition hash is unchanged. The new view's definition hash equals the local
  build of this file. Neither view has grants: `anon`, `authenticated` and
  `service_role` have no SELECT.
- Before/after fingerprints of the eight source tables (159 rows) and S4's 18
  `property_interest_summary` rows are identical, and so are the 47 constraints.
  There are no triggers, policies or open transactions.

## 8. Week 3 Task 2: final operational row counts (24 November 2026)

### Final operational row counts

Counted 24 Nov 2026 12:55 (Bahrain, UTC+3) with sql/03_verify_operational.sql, 99/99 assertions passed, main at 6c95171. Table 2 of the report quotes these numbers; they are the operational side of the reference run of sama_sync_now on Mon 23 Nov 2026 (run 1053638527435998).

| Schema | Table | Rows | Notes |
|---|---|---|---|
| agency_listings | agent | 15 | same as 17 Nov |
| agency_listings | property | 18 | same as 17 Nov |
| agency_listings | listing | 18 | same as 17 Nov |
| agency_listings | viewing | 30 | 30 seed rows; no form viewings since 17 Nov |
| franchise_office | realtor | 15 | same as 17 Nov |
| franchise_office | unit | 18 | same as 17 Nov |
| franchise_office | prospect | 15 | same as 17 Nov |
| franchise_office | showing | 30 | same as 17 Nov |
| **Total (8 source tables)** | | **159** | equals the 17 Nov total |

agency_listings.property_interest_summary (Flow 4 target, not a source table): 18 rows.

The verifier's table check now expects the five agency_listings base tables by name
(agent, listing, property, property_interest_summary, viewing), and the script ends
with a read-only per-table count of the 8 source tables and the Flow 4 target.
