-- IT8417 Week 2 / Ammar (S1) / Task 3 / Flow 4: MongoDB totals in PostgreSQL.
-- Run this file as one transaction. See docs/sync_back_target.md for the writer contract.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL search_path = pg_catalog;
SELECT pg_advisory_xact_lock(hashtext('it8417:S1:agency_listings'));

-- Create the target or upgrade its original rating check. Refuse other schema drift.
DO $flow4_contract$
DECLARE
    target_oid oid := to_regclass('agency_listings.property_interest_summary');
    actual_columns text[];
    actual_constraints text[];
    original_rating_check CONSTANT text :=
        'CHECK (comment_count = 0 AND avg_rating IS NULL OR comment_count > 0 AND avg_rating IS NOT NULL AND avg_rating >= 1::numeric AND avg_rating <= 5::numeric)';
    approved_rating_check CONSTANT text :=
        'CHECK (comment_count >= 0 AND (avg_rating IS NULL OR comment_count > 0 AND avg_rating >= 1::numeric AND avg_rating <= 5::numeric))';
    unchanged_constraints CONSTANT text[] := ARRAY[
        'CHECK (favorites_count >= 0)',
        'PRIMARY KEY (property_id)',
        'FOREIGN KEY (property_id) REFERENCES agency_listings.property(property_id) ON DELETE RESTRICT'
    ];
BEGIN
    IF target_oid IS NULL THEN
        CREATE TABLE agency_listings.property_interest_summary (
            property_id BIGINT NOT NULL,
            comment_count BIGINT NOT NULL,
            avg_rating NUMERIC,
            favorites_count BIGINT NOT NULL,
            synced_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT property_interest_summary_pkey PRIMARY KEY (property_id),
            CONSTRAINT property_interest_summary_property_id_fkey FOREIGN KEY (property_id)
                REFERENCES agency_listings.property (property_id) ON DELETE RESTRICT,
            CONSTRAINT property_interest_summary_comment_rating_valid CHECK (
                comment_count >= 0
                AND (avg_rating IS NULL OR (comment_count > 0 AND avg_rating BETWEEN 1 AND 5))
            ),
            CONSTRAINT property_interest_summary_favorites_nonnegative CHECK (favorites_count >= 0)
        );

        -- Keep the target private. The existing PostgreSQL owner connection can sync.
        ALTER TABLE agency_listings.property_interest_summary ENABLE ROW LEVEL SECURITY;
        target_oid := 'agency_listings.property_interest_summary'::regclass;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_class
        WHERE oid = target_oid AND relkind = 'r' AND relpersistence = 'p' AND NOT relispartition
    ) THEN
        RAISE EXCEPTION 'Flow 4 target is not a permanent, standalone table';
    END IF;

    SELECT array_agg(format('%s:%s:%s:%s', a.attname, format_type(a.atttypid, a.atttypmod),
                            a.attnotnull, coalesce(pg_get_expr(d.adbin, d.adrelid), '-'))
                     ORDER BY a.attnum)
    INTO actual_columns
    FROM pg_attribute a
    LEFT JOIN pg_attrdef d ON d.adrelid = a.attrelid AND d.adnum = a.attnum
    WHERE a.attrelid = target_oid AND a.attnum > 0 AND NOT a.attisdropped
        AND a.attidentity = '' AND a.attgenerated = '';

    IF actual_columns IS DISTINCT FROM ARRAY[
        'property_id:bigint:t:-',
        'comment_count:bigint:t:-',
        'avg_rating:numeric:f:-',
        'favorites_count:bigint:t:-',
        'synced_at:timestamp with time zone:t:CURRENT_TIMESTAMP'
    ] THEN
        RAISE EXCEPTION 'Flow 4 target columns differ from the migration. Review before changing the table';
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_class WHERE oid = target_oid AND relrowsecurity AND NOT relforcerowsecurity
    ) THEN
        RAISE EXCEPTION 'Flow 4 target has unexpected row-level security settings';
    END IF;

    SELECT array_agg(pg_get_constraintdef(oid, true) ORDER BY conname)
    INTO actual_constraints
    FROM pg_constraint WHERE conrelid = target_oid
        AND contype IN ('c', 'p', 'f', 'u', 'x');

    IF actual_constraints = array_prepend(original_rating_check, unchanged_constraints)
        AND EXISTS (
            SELECT 1 FROM pg_constraint
            WHERE conrelid = target_oid AND conname = 'property_interest_summary_comment_rating_valid'
                AND pg_get_constraintdef(oid, true) = original_rating_check
        )
    THEN
        -- Replace the check atomically and let PostgreSQL validate every existing summary.
        ALTER TABLE agency_listings.property_interest_summary
            DROP CONSTRAINT property_interest_summary_comment_rating_valid,
            ADD CONSTRAINT property_interest_summary_comment_rating_valid CHECK (
                comment_count >= 0
                AND (avg_rating IS NULL OR (comment_count > 0 AND avg_rating BETWEEN 1 AND 5))
            );

        SELECT array_agg(pg_get_constraintdef(oid, true) ORDER BY conname)
        INTO actual_constraints
        FROM pg_constraint WHERE conrelid = target_oid
            AND contype IN ('c', 'p', 'f', 'u', 'x');
    END IF;

    IF actual_constraints IS DISTINCT FROM array_prepend(approved_rating_check, unchanged_constraints) THEN
        RAISE EXCEPTION 'Flow 4 target constraints differ from the migration. Review before changing the table';
    END IF;
END
$flow4_contract$;

COMMIT;
