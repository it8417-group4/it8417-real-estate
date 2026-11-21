-- IT8417 Week 2 Task 2 / Ammar (S1) / CRUD demo on franchise_office.
-- INSERT, SELECT, UPDATE and DELETE on the four real tables (realtor, unit, prospect,
-- showing) inside ONE transaction that ends with ROLLBACK, so no seed row and no row
-- count changes. Run the whole file top to bottom (Supabase SQL Editor or psql -f).
-- Every step checks its own result; a failed check stops the script with an error and
-- PostgreSQL rolls everything back. The SELECT after ROLLBACK proves nothing was kept.
-- Demo rows use IDs no seed row uses (realtor 9201, unit 9002, prospect 9601,
-- showings 9301-9302; the seed uses 201-215, 2001-2018, 601-615, 3001-3030) and say DEMO.
-- This schema is deliberately different from agency_listings: unit stores asking_price
-- and agent_name as plain TEXT (no link to realtor), and showing stores shown_at and
-- offer_made as TEXT. The demo writes clean values; the planted dirty rows are untouched.

-- REPEATABLE READ: every statement sees the same snapshot, so a teammate's insert made
-- while this runs cannot disturb the row-count checks.
BEGIN ISOLATION LEVEL REPEATABLE READ;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

-- 0. Baseline: remember the row counts (temporary table, gone at the end) and make sure
--    no real row already uses a demo ID, so the script can never touch real data.
CREATE TEMP TABLE crud_baseline ON COMMIT DROP AS
SELECT 'realtor' AS table_name, count(*) AS row_count FROM franchise_office.realtor
UNION ALL SELECT 'unit', count(*) FROM franchise_office.unit
UNION ALL SELECT 'prospect', count(*) FROM franchise_office.prospect
UNION ALL SELECT 'showing', count(*) FROM franchise_office.showing;

DO $check$
BEGIN
    IF EXISTS (SELECT 1 FROM franchise_office.realtor WHERE realtor_id = 9201)
       OR EXISTS (SELECT 1 FROM franchise_office.unit WHERE unit_id = 9002)
       OR EXISTS (SELECT 1 FROM franchise_office.prospect WHERE prospect_id = 9601)
       OR EXISTS (SELECT 1 FROM franchise_office.showing WHERE showing_id IN (9301, 9302)) THEN
        RAISE EXCEPTION 'A demo ID is already used by a real row. Nothing was changed.';
    END IF;
END
$check$;

-- 1. CREATE (INSERT): unit and prospect before showing, because showing has foreign keys
--    to both. unit.agent_name is only the realtor's name as text, not a key.
INSERT INTO franchise_office.realtor (realtor_id, realtor_name, work_email, mobile, branch_name, license_id)
VALUES (9201, 'DEMO Realtor Task2', 'demo.realtor.task2@example.test', '+973 0000 9201', 'Saar Branch', 'TEST-DEMO-9201');

INSERT INTO franchise_office.unit (unit_id, street_address, city, property_type, bedrooms, area_sqm,
                                   asking_price, agent_name, description, unit_status)
VALUES (9002, 'DEMO villa 2, road 9002, saar', 'Saar', 'Villa', 4, 310.00,
        '98000', 'DEMO Realtor Task2',
        'DEMO row for the Task 2 CRUD script. It is rolled back and never kept.', 'Available');

INSERT INTO franchise_office.prospect (prospect_id, prospect_name, email, phone, preferred_area, max_budget, lead_status)
VALUES (9601, 'DEMO Prospect Task2', 'demo.prospect.task2@example.test', '+973 0000 9601', 'Saar', 100000.00, 'New');

INSERT INTO franchise_office.showing (showing_id, unit_id, prospect_id, shown_at, duration_minutes, offer_made, price_at_viewing, showing_status)
VALUES (9301, 9002, 9601, '2026-11-22', 25, 'N', 98000.00, 'Completed'),
       (9302, 9002, 9601, '2026-11-23', NULL, NULL, 98000.00, 'Scheduled');

DO $check$
BEGIN
    IF (SELECT row_count FROM crud_baseline WHERE table_name = 'realtor') + 1 <> (SELECT count(*) FROM franchise_office.realtor)
       OR (SELECT row_count FROM crud_baseline WHERE table_name = 'unit') + 1 <> (SELECT count(*) FROM franchise_office.unit)
       OR (SELECT row_count FROM crud_baseline WHERE table_name = 'prospect') + 1 <> (SELECT count(*) FROM franchise_office.prospect)
       OR (SELECT row_count FROM crud_baseline WHERE table_name = 'showing') + 2 <> (SELECT count(*) FROM franchise_office.showing) THEN
        RAISE EXCEPTION 'INSERT check failed: expected +1 realtor, +1 unit, +1 prospect, +2 showings';
    END IF;
END
$check$;

-- 2. READ (SELECT): the new unit with its showings counted per unit. The realtor can only
--    be found by matching the text name (trimmed, lower case), because there is no FK.
SELECT u.unit_id, u.street_address, u.asking_price, u.unit_status,
       r.realtor_id, r.branch_name,
       count(s.showing_id) AS showings,
       count(DISTINCT s.prospect_id) AS prospects
FROM franchise_office.unit AS u
LEFT JOIN franchise_office.realtor AS r ON lower(btrim(r.realtor_name)) = lower(btrim(u.agent_name))
LEFT JOIN franchise_office.showing AS s ON s.unit_id = u.unit_id
WHERE u.unit_id = 9002
GROUP BY u.unit_id, r.realtor_id;

DO $check$
BEGIN
    IF (SELECT count(*) FROM franchise_office.showing WHERE unit_id = 9002) <> 2
       OR NOT EXISTS (SELECT 1 FROM franchise_office.unit AS u
                      JOIN franchise_office.realtor AS r ON lower(btrim(r.realtor_name)) = lower(btrim(u.agent_name))
                      WHERE u.unit_id = 9002 AND r.realtor_id = 9201) THEN
        RAISE EXCEPTION 'SELECT check failed: unit 9002 should have 2 showings and resolve to realtor 9201';
    END IF;
END
$check$;

-- 3. UPDATE: the scheduled showing takes place with an offer, the prospect becomes
--    Interested and the unit is sold at a reduced price (still TEXT in this schema).
UPDATE franchise_office.showing
SET showing_status = 'Completed', duration_minutes = 35, offer_made = 'Y'
WHERE showing_id = 9302;

UPDATE franchise_office.prospect
SET lead_status = 'Interested'
WHERE prospect_id = 9601;

UPDATE franchise_office.unit
SET asking_price = '95000', unit_status = 'Sold'
WHERE unit_id = 9002;

DO $check$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM franchise_office.showing
                   WHERE showing_id = 9302 AND showing_status = 'Completed' AND offer_made = 'Y' AND duration_minutes = 35)
       OR NOT EXISTS (SELECT 1 FROM franchise_office.prospect WHERE prospect_id = 9601 AND lead_status = 'Interested')
       OR NOT EXISTS (SELECT 1 FROM franchise_office.unit WHERE unit_id = 9002 AND asking_price = '95000' AND unit_status = 'Sold') THEN
        RAISE EXCEPTION 'UPDATE check failed: showing 9302, prospect 9601 or unit 9002 not updated';
    END IF;
END
$check$;

-- 3b. The constraints still protect the data: an unknown status breaks
--     CHECK showing_status_valid. The DO block expects that error and undoes only it.
DO $check$
BEGIN
    UPDATE franchise_office.showing SET showing_status = 'Done' WHERE showing_id = 9301;
    RAISE EXCEPTION 'Constraint check failed: an unknown showing status was accepted';
EXCEPTION WHEN check_violation THEN
    NULL;  -- expected: the CHECK constraint rejected the update
END
$check$;

-- 4. DELETE: children before parents. Deleting the unit while it still has showings
--    must fail, because showing_unit_id_fkey is ON DELETE RESTRICT. PostgreSQL 17
--    (Supabase) reports this as foreign_key_violation (SQLSTATE 23503), PostgreSQL 18
--    as restrict_violation (23001); both are accepted. Then the rows go in FK order.
--    The realtor goes last by choice: nothing stops deleting it first, since
--    unit.agent_name is plain text, which is exactly the weakness of this schema's design.
DO $check$
BEGIN
    DELETE FROM franchise_office.unit WHERE unit_id = 9002;
    RAISE EXCEPTION 'FK check failed: a unit with showings was deleted';
EXCEPTION WHEN foreign_key_violation OR restrict_violation THEN
    NULL;  -- expected: showing_unit_id_fkey blocks the delete
END
$check$;

DELETE FROM franchise_office.showing WHERE showing_id IN (9301, 9302);
DELETE FROM franchise_office.unit WHERE unit_id = 9002;
DELETE FROM franchise_office.prospect WHERE prospect_id = 9601;
DELETE FROM franchise_office.realtor WHERE realtor_id = 9201;

DO $check$
BEGIN
    IF EXISTS (
        SELECT b.table_name
        FROM crud_baseline AS b
        JOIN (SELECT 'realtor' AS table_name, count(*) AS row_count FROM franchise_office.realtor
              UNION ALL SELECT 'unit', count(*) FROM franchise_office.unit
              UNION ALL SELECT 'prospect', count(*) FROM franchise_office.prospect
              UNION ALL SELECT 'showing', count(*) FROM franchise_office.showing) AS now_counts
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
SELECT 'franchise_office.realtor' AS table_name, count(*) AS row_count,
       count(*) FILTER (WHERE realtor_id = 9201) AS demo_rows_left
FROM franchise_office.realtor
UNION ALL
SELECT 'franchise_office.unit', count(*), count(*) FILTER (WHERE unit_id = 9002)
FROM franchise_office.unit
UNION ALL
SELECT 'franchise_office.prospect', count(*), count(*) FILTER (WHERE prospect_id = 9601)
FROM franchise_office.prospect
UNION ALL
SELECT 'franchise_office.showing', count(*), count(*) FILTER (WHERE showing_id IN (9301, 9302))
FROM franchise_office.showing;
