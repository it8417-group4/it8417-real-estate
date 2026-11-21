-- IT8417 Week 2 Task 2 / Ammar (S1) / CRUD demo on agency_listings.
-- INSERT, SELECT, UPDATE and DELETE on the four real tables (agent, property, listing,
-- viewing) inside ONE transaction that ends with ROLLBACK, so no seed row and no row
-- count changes. Run the whole file top to bottom (Supabase SQL Editor or psql -f).
-- Every step checks its own result; a failed check stops the script with an error and
-- PostgreSQL rolls everything back. The SELECT after ROLLBACK proves nothing was kept.
-- Demo rows use IDs no seed row uses (agent 9101, property 9001, listing 9501,
-- viewings 9401-9402; the seed uses 101-115, 1001-1018, 501-518, 4001-4030) and say DEMO.

-- REPEATABLE READ: every statement sees the same snapshot, so a teammate's insert made
-- while this runs cannot disturb the row-count checks.
BEGIN ISOLATION LEVEL REPEATABLE READ;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

-- 0. Baseline: remember the row counts (temporary table, gone at the end) and make sure
--    no real row already uses a demo ID, so the script can never touch real data.
CREATE TEMP TABLE crud_baseline ON COMMIT DROP AS
SELECT 'agent' AS table_name, count(*) AS row_count FROM agency_listings.agent
UNION ALL SELECT 'property', count(*) FROM agency_listings.property
UNION ALL SELECT 'listing', count(*) FROM agency_listings.listing
UNION ALL SELECT 'viewing', count(*) FROM agency_listings.viewing;

DO $check$
BEGIN
    IF EXISTS (SELECT 1 FROM agency_listings.agent WHERE agent_id = 9101)
       OR EXISTS (SELECT 1 FROM agency_listings.property WHERE property_id = 9001)
       OR EXISTS (SELECT 1 FROM agency_listings.listing WHERE listing_id = 9501)
       OR EXISTS (SELECT 1 FROM agency_listings.viewing WHERE viewing_id IN (9401, 9402)) THEN
        RAISE EXCEPTION 'A demo ID is already used by a real row. Nothing was changed.';
    END IF;
END
$check$;

-- 1. CREATE (INSERT): parents first, because listing and viewing have foreign keys.
INSERT INTO agency_listings.agent (agent_id, full_name, email, phone, office_code, license_number)
VALUES (9101, 'DEMO Agent Task2', 'demo.agent.task2@example.test', '+973 0000 9101', 'SEEF', 'TEST-DEMO-9101');

INSERT INTO agency_listings.property (property_id, address, city, property_type, bedrooms, area_sqm, description, construction_year)
VALUES (9001, 'DEMO Villa 1, Road 9001, Saar', 'Saar', 'Villa', 4, 320.00,
        'DEMO row for the Task 2 CRUD script. It is rolled back and never kept.', 2021);

INSERT INTO agency_listings.listing (listing_id, property_id, agent_id, asking_price, listed_at, status, commission_rate)
VALUES (9501, 9001, 9101, 125000.00, DATE '2026-11-22', 'Active', 2.00);

INSERT INTO agency_listings.viewing (viewing_id, listing_id, buyer_name, viewing_date, duration_minutes, offer_made, offered_price, viewing_status)
VALUES (9401, 9501, 'DEMO Buyer A', TIMESTAMP '2026-11-22 10:00', 30, false, NULL, 'Completed'),
       (9402, 9501, 'DEMO Buyer B', TIMESTAMP '2026-11-23 17:30', NULL, NULL, NULL, 'Scheduled');

DO $check$
BEGIN
    IF (SELECT row_count FROM crud_baseline WHERE table_name = 'agent') + 1 <> (SELECT count(*) FROM agency_listings.agent)
       OR (SELECT row_count FROM crud_baseline WHERE table_name = 'property') + 1 <> (SELECT count(*) FROM agency_listings.property)
       OR (SELECT row_count FROM crud_baseline WHERE table_name = 'listing') + 1 <> (SELECT count(*) FROM agency_listings.listing)
       OR (SELECT row_count FROM crud_baseline WHERE table_name = 'viewing') + 2 <> (SELECT count(*) FROM agency_listings.viewing) THEN
        RAISE EXCEPTION 'INSERT check failed: expected +1 agent, +1 property, +1 listing, +2 viewings';
    END IF;
END
$check$;

-- 2. READ (SELECT): the new listing joined to its property and agent, with its viewings
--    and offers counted (LEFT JOIN keeps the listing even if it had no viewings).
SELECT l.listing_id, p.address, a.full_name AS agent_name, l.asking_price, l.status,
       count(v.viewing_id) AS viewings,
       count(v.viewing_id) FILTER (WHERE v.offer_made) AS offers
FROM agency_listings.listing AS l
JOIN agency_listings.property AS p ON p.property_id = l.property_id
JOIN agency_listings.agent AS a ON a.agent_id = l.agent_id
LEFT JOIN agency_listings.viewing AS v ON v.listing_id = l.listing_id
WHERE l.listing_id = 9501
GROUP BY l.listing_id, p.address, a.full_name;

DO $check$
BEGIN
    IF (SELECT count(*) FROM agency_listings.viewing WHERE listing_id = 9501) <> 2
       OR (SELECT count(*) FROM agency_listings.viewing WHERE listing_id = 9501 AND offer_made) <> 0 THEN
        RAISE EXCEPTION 'SELECT check failed: listing 9501 should have 2 viewings and 0 offers';
    END IF;
END
$check$;

-- 3. UPDATE: the scheduled viewing takes place and the buyer makes an offer, then the
--    listing is marked Sold. Only the demo rows match these WHERE clauses.
UPDATE agency_listings.viewing
SET viewing_status = 'Completed', duration_minutes = 40, offer_made = true, offered_price = 118000.00
WHERE viewing_id = 9402;

UPDATE agency_listings.listing
SET status = 'Sold'
WHERE listing_id = 9501;

DO $check$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM agency_listings.viewing
                   WHERE viewing_id = 9402 AND viewing_status = 'Completed' AND offer_made AND offered_price = 118000.00)
       OR NOT EXISTS (SELECT 1 FROM agency_listings.listing WHERE listing_id = 9501 AND status = 'Sold') THEN
        RAISE EXCEPTION 'UPDATE check failed: viewing 9402 or listing 9501 not updated';
    END IF;
END
$check$;

-- 3b. The constraints still protect the data: an offer price without an offer breaks
--     CHECK viewing_offer_consistent. The DO block expects that error and undoes only it.
DO $check$
BEGIN
    UPDATE agency_listings.viewing SET offer_made = false, offered_price = 99000.00 WHERE viewing_id = 9401;
    RAISE EXCEPTION 'Constraint check failed: an offer price without an offer was accepted';
EXCEPTION WHEN check_violation THEN
    NULL;  -- expected: the CHECK constraint rejected the update
END
$check$;

-- 4. DELETE: children before parents. Deleting the property while its listing still
--    exists must fail, because listing_property_id_fkey is ON DELETE RESTRICT.
--    PostgreSQL 17 (Supabase) reports this as foreign_key_violation (SQLSTATE 23503),
--    PostgreSQL 18 as restrict_violation (23001); both are accepted. Then the rows go
--    in FK order.
DO $check$
BEGIN
    DELETE FROM agency_listings.property WHERE property_id = 9001;
    RAISE EXCEPTION 'FK check failed: a property with a listing was deleted';
EXCEPTION WHEN foreign_key_violation OR restrict_violation THEN
    NULL;  -- expected: listing_property_id_fkey blocks the delete
END
$check$;

DELETE FROM agency_listings.viewing WHERE viewing_id IN (9401, 9402);
DELETE FROM agency_listings.listing WHERE listing_id = 9501;
DELETE FROM agency_listings.property WHERE property_id = 9001;
DELETE FROM agency_listings.agent WHERE agent_id = 9101;

DO $check$
BEGIN
    IF EXISTS (
        SELECT b.table_name
        FROM crud_baseline AS b
        JOIN (SELECT 'agent' AS table_name, count(*) AS row_count FROM agency_listings.agent
              UNION ALL SELECT 'property', count(*) FROM agency_listings.property
              UNION ALL SELECT 'listing', count(*) FROM agency_listings.listing
              UNION ALL SELECT 'viewing', count(*) FROM agency_listings.viewing) AS now_counts
          ON now_counts.table_name = b.table_name
        WHERE now_counts.row_count <> b.row_count
    ) THEN
        RAISE EXCEPTION 'DELETE check failed: row counts differ from the baseline';
    END IF;
END
$check$;

-- 5. Undo everything: nothing from this script is kept.
ROLLBACK;

-- After ROLLBACK: the row counts are the real ones and no demo row exists.
SELECT 'agency_listings.agent' AS table_name, count(*) AS row_count,
       count(*) FILTER (WHERE agent_id = 9101) AS demo_rows_left
FROM agency_listings.agent
UNION ALL
SELECT 'agency_listings.property', count(*), count(*) FILTER (WHERE property_id = 9001)
FROM agency_listings.property
UNION ALL
SELECT 'agency_listings.listing', count(*), count(*) FILTER (WHERE listing_id = 9501)
FROM agency_listings.listing
UNION ALL
SELECT 'agency_listings.viewing', count(*), count(*) FILTER (WHERE viewing_id IN (9401, 9402))
FROM agency_listings.viewing;
