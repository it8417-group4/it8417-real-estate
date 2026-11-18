# Flow 4 PostgreSQL target

Ammar (S1) owns [the PostgreSQL migration](../sql/07_sync_back_target.sql). Mohammed Mahmood (S4) owns the MongoDB writer. The target is available in the shared Supabase project. S4's confirmation of the column contract is pending in the [decision log](decisions.md). See the Week 2 Work Package, pp. 4 and 7 for the target and p. 21 for the writer.

## Column contract proposed for S4

`agency_listings.property_interest_summary` stores the latest MongoDB totals for one agency property per row. Take the original integer `_id` from `real_estate.property_interest`, following [the import mapping](../mongodb/01_import.py). The target's primary key is also a foreign key to the original agency property. The foreign key prevents deleting an agency property while a summary references it.

| Column | PostgreSQL type | Value to send |
|---|---|---|
| `property_id` | `BIGINT`, primary key and foreign key | MongoDB `_id`, equal to `agency_listings.property.property_id`. |
| `comment_count` | `BIGINT NOT NULL` | Number of comments with a numeric rating from 1 to 5, matching the rated comments in [S4's existing aggregation](../mongodb/05_aggregations.py). Send 0 when none qualify. |
| `avg_rating` | `NUMERIC`, nullable | Mean of those same ratings, from 1 to 5. Send SQL `NULL` when the count is 0. Keep the computed precision in storage and round only for display. |
| `favorites_count` | `BIGINT NOT NULL` | The document's nonnegative integer `favorites` counter. Send 0 if it has not been set. |
| `synced_at` | `TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP` | Omit from the insert values so PostgreSQL assigns the refresh transaction timestamp. Use the new value on conflict too. |

## Write and verify a refresh

1. Produce one aggregate per imported property, including properties that have lost their last comment. The same result row carries both the count and the average. Flag any aggregate whose ID has no source property.
2. Use the team's authorized PostgreSQL connection, as in S4's import, and bind the four values as driver parameters. The shared database owner connection was verified with row level security enabled on the target. The migration adds no grants or public policies.
3. Run the upserts in one transaction per refresh. The primary key keeps one row per property. Each successful refresh replaces the totals and advances `synced_at`. A property omitted from a refresh keeps its previous summary.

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

S4 still needs to confirm the column contract, implement and run `mongodb/07_sync_back.py`, and compare three properties against Atlas. This verification covers the PostgreSQL target.
