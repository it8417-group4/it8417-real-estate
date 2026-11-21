# Flow 4 PostgreSQL target

Ammar (S1) owns [the PostgreSQL migration](../sql/07_sync_back_target.sql). Mohammed Mahmood (S4) approved the column contract, as recorded in the [decision log](decisions.md), and owns [the MongoDB writer](../mongodb/07_sync_back.py). See the Week 2 Work Package, pp. 4 and 7 for the target and p. 21 for the writer.

## Approved column contract

`agency_listings.property_interest_summary` stores the latest MongoDB totals for one agency property per row. Take the original integer `_id` from `real_estate.property_interest`, following [the import mapping](../mongodb/01_import.py). The target's primary key is also a foreign key to the original agency property. The foreign key prevents deleting an agency property while a summary references it.

| Column | PostgreSQL type | Value to send |
|---|---|---|
| `property_id` | `BIGINT`, primary key and foreign key | MongoDB `_id`, equal to `agency_listings.property.property_id`. |
| `comment_count` | `BIGINT NOT NULL` | Count every buyer comment, including comments without a rating. Send 0 when there are no comments. |
| `avg_rating` | `NUMERIC`, nullable | Average of the valid numeric ratings from 1 to 5. Send SQL `NULL` when there are no ratings, including when the property has buyer comments. The current S4 writer rounds the average to two decimal places. |
| `favorites_count` | `BIGINT NOT NULL` | The document's nonnegative integer `favorites` counter. Send 0 if it has not been set. |
| `synced_at` | `TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP` | Synchronization timestamp. Use the refresh transaction time on both insert and conflict. The writer can use the default or pass PostgreSQL `NOW()`. |

The approved check requires a nonnegative comment count. When an average is present, the count must be positive and the average must be between 1 and 5. The migration can upgrade the original check in place. It validates existing summaries inside the same transaction.

## Write and verify a refresh

1. Produce one aggregate per imported property, including properties that have lost their last comment. The same result row carries both the count and the average. Flag any aggregate whose ID has no source property.
2. Use psycopg2 with S4's configured `SUPABASE_POOLER_URL` and `sslmode="require"`. Bind the four values as driver parameters. The target retains row level security. S4 owns testing with the writer's configured role.
3. Run the upserts in one transaction per refresh. The primary key keeps one row per property. Each successful refresh replaces the totals and records the transaction timestamp. A property omitted from a refresh keeps its previous summary.

```sql
INSERT INTO agency_listings.property_interest_summary
    (property_id, comment_count, avg_rating, favorites_count)
VALUES (%s, %s, %s, %s)  -- psycopg2 parameters
ON CONFLICT (property_id) DO UPDATE SET
    comment_count = EXCLUDED.comment_count,
    avg_rating = EXCLUDED.avg_rating,
    favorites_count = EXCLUDED.favorites_count,
    synced_at = EXCLUDED.synced_at;
```

After the writer runs, compare the three totals for the same three property IDs in PostgreSQL and MongoDB. For an average, compare at the precision of the MongoDB result. Include a property without rated comments if available. Re-run and confirm the same IDs and totals with one row per ID and the new refresh timestamp.

```sql
SELECT property_id, comment_count, avg_rating, favorites_count, synced_at
FROM agency_listings.property_interest_summary
ORDER BY property_id;
```

## Verification on 18 November 2026

The migration ran on the shared `it8417-real-estate` Supabase production branch, database `postgres`. A fresh catalog query verified the five columns, primary and foreign keys, checks and row level security. Reapplying the migration retained the same table and structure. A transaction inserted a test summary for existing property `1001` and upserted it twice. The row count for that key stayed at one and the values and timestamp matched. A fresh read after `ROLLBACK` found zero rows in the new table. All eight source tables retained their row counts and fingerprints (159 source rows). Twelve isolated PostgreSQL checks also passed, including rejection of duplicate keys, unknown property IDs and invalid totals.

## Rating check correction on 21 November 2026

The 18 November check required a non-NULL average whenever `comment_count > 0`. That conflicts with the approved mapping, because a property can have buyer comments without any rating. In that case S4 sends `comment_count > 0` and `avg_rating = NULL`. Only `property_interest_summary_comment_rating_valid` was replaced:

| | Definition (`pg_get_constraintdef`) |
|---|---|
| Before | `CHECK (comment_count = 0 AND avg_rating IS NULL OR comment_count > 0 AND avg_rating IS NOT NULL AND avg_rating >= 1::numeric AND avg_rating <= 5::numeric)` |
| After | `CHECK (comment_count >= 0 AND (avg_rating IS NULL OR comment_count > 0 AND avg_rating >= 1::numeric AND avg_rating <= 5::numeric))` |

The correction was applied by running this repository's `sql/07_sync_back_target.sql` in the Supabase SQL Editor of `it8417-real-estate`, branch `main` (production), database `postgres` (PostgreSQL 17.11). The script replaces the check in one transaction, and only when the table's columns, constraint definitions and RLS flags match the original migration exactly. PostgreSQL validated the existing rows. Running the script a second time made no change.

Evidence from the same session:

- **Rolled-back behaviour tests on property `1001`, 13/13 PASS after the change.** Accepted: zero comments with NULL; comments with NULL; average 3.33, 1 and 5. Rejected with `23514`: average 0.99 and 5.01; negative comment count; negative favorites; an average with zero comments. Also rejected: a duplicate `property_id` plain insert (`23505`) and an unknown property (`23503`). Three repeated upserts left one row with the latest values. Before the change, the same suite failed both comments-without-ratings cases with `23514`: the single upsert and the repeated upsert.
- **Before/after catalog and data snapshots.** The snapshots differ only in the definition and OID of this one check. The columns did not change. The other check (`favorites_nonnegative`), the primary key and the foreign key (`ON DELETE RESTRICT`) kept their constraint OIDs. The primary-key index definition did not change. RLS stayed enabled and not forced. The target still has no policies, and `anon`, `authenticated` and `service_role` still have no table privileges.
- **Existing data was kept.** The 18 rows from S4's sync (`synced_at` 2026-11-18 15:43:35 UTC) kept the same fingerprint. There were 0 orphans and 0 rows violating the new check. The eight source tables (159 rows) kept identical counts and MD5 fingerprints. No test row remained.

## Remaining S4 responsibilities

S4 confirmed that 18 property IDs matched during Flow 2. S4's [Week 2 notes](report_notes/S4_mahmood.md) also report his earlier Flow 4 run, including a rollback test, permission and RLS checks, and 18 synchronized rows. In his approval, S4 kept the live sync and the INSERT/UPDATE and RLS tests with the writer's connection role. The Week 2 Work Package (p. 21) also gives S4's Flow 4 definition of done: three spot-checked properties match the MongoDB aggregation. A rerun after this check change is recommended but not required for data correctness, because no existing row had comments without a rating.
