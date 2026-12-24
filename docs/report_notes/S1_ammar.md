# Report notes: Ammar (S1), Operational PostgreSQL

Weeks 1 and 2, written on 22 November 2026. These notes feed report section 2 (database design
and justification) and give evidence for sections 3, 5 and 6. Counts come from the repository or
from checks recorded on the dates given.

## 1. What I built

| When | Work | Files | Commit |
|---|---|---|---|
| Week 1, 29–30 Oct | Both schemas, 41 seed rows (five per table, six viewings) with planted dirty data, a read-only verifier and the ERD | `sql/01_agency_listings.sql`, `sql/02_franchise_office.sql`, `sql/03_verify_operational.sql`, `docs/schema_design.md`, `docs/erd_operational_v0.png` | `d520907`, `f68199e`, `a96f9a9` |
| 17 Nov | Seed expanded from 41 to 159 rows (Task 1) | `sql/03_seed_expand.sql` | `e0211a1` (PR #1) |
| 18–21 Nov | Flow 4 target `agency_listings.property_interest_summary` (Task 3) | `sql/07_sync_back_target.sql` | `89dc9d0`, `3ea579b` |
| 21–22 Nov | One CRUD script per schema and two views (Task 2) | `sql/04_crud_agency.sql`, `sql/05_crud_franchise.sql`, `sql/06_views.sql` | `dfc1132`, `eaf1711` |
| 21–22 Nov | Operational page and "Add a viewing" form (Tasks 4 and 7) | `app/pages/1_Operational.py` | `dfc1132`, `10732e7` |

## 2. Two schemas for the same business

The brief asks for two operational schemas that describe the same entities with deliberately
different structures. I designed `agency_listings` as the normalised reference system and
`franchise_office` as a looser system from a second office, so that the warehouse ETL has real
reconciliation work to do instead of a straight copy.

| | `agency_listings` | `franchise_office` |
|---|---|---|
| Tables | `agent`, `property`, `listing`, `viewing` | `realtor`, `unit`, `prospect`, `showing` |
| Property and agent | `listing` resolves the many-to-many link: FKs to `property` and `agent`, plus `asking_price`, `listed_at` and `status` | `unit` holds `asking_price` and `agent_name` itself; `agent_name` is plain text with no FK to `realtor` |
| Viewing event | `viewing` → `listing` (FK); the buyer is a `buyer_name` text column | `showing` → `unit` (FK) and, optionally, `prospect` (FK); no listing table |
| Data types | `NUMERIC` prices, `TIMESTAMP` dates, `BOOLEAN` `offer_made` | `asking_price`, `shown_at` and `offer_made` stored as `TEXT` |
| Price measure | `offered_price` is the buyer's offer | `price_at_viewing` is the advertised price at the time, not an offer |
| Integrity | CHECKs: duration above 0, a price only with an offer, non-blank buyer | No CHECK on `showing.duration_minutes`, so negative values are accepted |

The agency design avoids update anomalies. A change of agent or price touches one `listing` row,
and the foreign keys make an orphan viewing impossible. The franchise design is quicker to fill
in, but it repeats the agent's name on every unit and cannot guarantee that the name matches a
realtor, so one typo creates an apparently new agent. The difference is not simply normalised
versus denormalised, however. Buyers are normalised only in the franchise schema (`prospect`),
while the agency schema keeps them as text, so staging has to reconcile in both directions.

Both schemas use explicit `BIGINT` source IDs rather than sequences, in separate ranges
(properties 1001–1018, units 2001–2018). This matters downstream: MongoDB (`_id = property_id`)
and pgvector reuse the agency property IDs. All five foreign keys are indexed and use
`ON DELETE RESTRICT`. Every table also carries two internal columns, for example
`agent.internal_notes` and `agent.desk_extension`, that the ETL drops; the brief requires at least
two excluded columns per table.

## 3. Planted dirty data

Dirty values stay dirty in PostgreSQL; cleaning belongs to Ahmed's (S2) staging layer. On
17 November I expanded the seed from 41 to 159 rows. Every Week 1 row and ID was kept, 118 rows
were added, and each dirty case appears at least three times. `sql/03_verify_operational.sql`
asserts every expected count. On Supabase it passed 99/99 assertions, and running the expansion a
second time left all eight row counts and table fingerprints unchanged.

| Case | Where | Count | Staging treatment (S2 contract) |
|---|---|---:|---|
| Price text: `145,000`, `BHD 180000`, `210K`, empty | `unit.asking_price` | 4 / 5 / 3 / 3 | Strip separators and currency, × 1000 for K, empty → NULL |
| Dates: ISO, `DD/MM/YYYY`, `DD-MM-YYYY`, `27 Aug 2026` | `showing.shown_at` | 10 / 8 / 6 / 6 | Parse day-first |
| Eight boolean spellings (`Y`, `yes`, `1`, `TRUE`, `N`, `no`, `0`, `FALSE`) | `showing.offer_made` | 30 | Map to TRUE / FALSE |
| Negative duration | showings 3004, 3009, 3018, 3024 | 4 | NULL |
| Missing values | phones, bedrooms, area, durations | 3 in each of 8 columns | Keep NULL |
| Case and spacing | `unit.property_type`, `realtor.realtor_name` | 11 / 5 | Standardise |
| Cross-schema duplicates | property/unit pairs such as 1001/2001; agent/realtor pairs | 6 / 4 pairs | Normalised address; name **and** licence |
| Repeated agency events | viewings 4001/4002, 4007/4008, 4010/4011 | 3 extra rows | Lowest ID survives |

Two false-positive controls test the matching rules. Property 1009 (villa 41) and unit 2009
(villa 42) are on the same road but must stay distinct, and agent 115 and realtor 215 share a name
but have different licences. From these cases the expected staging output is 30 properties,
26 agents and 57 events; Ahmed's recorded run on 18 November produced exactly those counts.

![Operational page on Streamlit Cloud: raw viewing and showing rows side by side](img/S1_2026-12-25_fig29_schema_toggle.png)

*Figure 1. Operational page on Streamlit Cloud, 23 December 2026: the row counts of both schemas, and viewing
beside showing as stored. The showings keep the planted formats (`30/10/2026`, `24-08-2026`,
`Y` and `yes`) and a negative duration (−15). The first version of 21 November is in the git history.*

## 4. CRUD scripts and views

`sql/04_crud_agency.sql` and `sql/05_crud_franchise.sql` run INSERT, SELECT, UPDATE and DELETE on
all four tables of each schema inside one `REPEATABLE READ` transaction that ends with
`ROLLBACK`. Each script first checks that its demo IDs (9001–9601) are unused, and a `DO` block
after every step raises an error if the result is not exactly as expected. Each script also breaks
a CHECK constraint on purpose and tries to delete a parent row that still has children, to show
that the database itself rejects both. On Supabase on 22 November both scripts finished, all eight
row counts were unchanged and no demo rows were left. The first agency run stopped inside the
expected-error block, because PostgreSQL 17 reports a RESTRICT violation as 23503 rather than
23001. The rollback meant nothing was kept, and the block now accepts both codes.

Both views use `security_invoker = true` and have no grants, so they never expose more than the
base tables do.

- `agency_listings.v_listing_activity` returns one row per listing. It joins `listing`, `property`
  and `agent`, LEFT JOINs `viewing`, and groups by listing with `count`,
  `count(*) FILTER (WHERE offer_made)` and `max`. The LEFT JOIN keeps listings that have no
  viewings. In production it returns 18 listings, 30 viewings and 14 offers, and it is shown on the
  Operational page (Figure 1).
- `agency_listings.v_monthly_viewing_comparison` compares the two schemas month by month
  (Figure 2). One CTE aggregates agency viewings. Another reads the franchise `TEXT` dates with the
  same day-first rules as the staging contract and uses `pg_input_is_valid()`, so an unreadable
  date gives a NULL month instead of an error. A `FULL OUTER JOIN` on the month keeps a month that
  only one office has, and `sum(...) OVER` adds running totals. Both sides total 30 events.

This view involves a trade-off. It repeats the date rules of S2's staging layer, so if those
rules change, the view has to change with them. Its counts are raw source events and still include
the three repeated agency viewings.

![Result grid of v_monthly_viewing_comparison in the Supabase SQL Editor](img/S1_2026-11-22_cross_schema_view_supabase.png)

*Figure 2. `SELECT * FROM agency_listings.v_monthly_viewing_comparison;` in the Supabase SQL
Editor (production), 22 November 2026. Cropped to the result grid; the two running-total columns
are off-screen to the right.*

## 5. Validation and limitations

- **Flow 4 target.** `agency_listings.property_interest_summary` holds one row per property:
  `property_id` (PK and FK to `property`), `comment_count`, nullable `avg_rating`,
  `favorites_count` and `synced_at`. Mohammed Mahmood (S4), who writes to it, approved the
  columns on 21 November. The same day I replaced one CHECK that wrongly rejected comments without
  a rating; 13/13 rolled-back tests passed.
- **Operational page.** It reads through one cached, read-only connection built from the
  `SUPABASE_POOLER_URL` secret. 131/131 automated AppTest checks passed on a local replica with the
  same data as production, and the page was checked on Streamlit Cloud on 21 November.
- **"Add a viewing" form.** It writes in its own short transaction. Because the source IDs have no
  sequence, the new `viewing_id` is `max + 1`, taken under a transaction-level advisory lock so
  that two submissions cannot receive the same ID. One test viewing added from Streamlit Cloud was
  read back in Supabase and then removed.
- **Known failure.** `sql/03_verify_operational.sql` still expects four base tables in
  `agency_listings`. Since 18 November the Flow 4 table makes five. This is the verifier's only
  failure, and I will fix it in Week 3. (Fixed on 24 Nov 2026, see `docs/decisions.md`.)
- **Not shown yet.** A new viewing travelling through Sync now into `fact_viewing` has not been
  demonstrated. It depends on Sama's (S3) job run and on the Databricks secrets on Streamlit Cloud.
