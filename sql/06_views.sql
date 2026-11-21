-- IT8417 Week 2 / Ammar (S1) / views over the operational schemas.
-- v_listing_activity is shown on app/pages/1_Operational.py (Task 4). Task 2 adds its
-- second view and the CRUD scripts (sql/04_crud_agency.sql, sql/05_crud_franchise.sql).
-- Run this file as one transaction. Additive only: it creates or replaces views and never
-- changes table data, keys, RLS or grants.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SELECT pg_advisory_xact_lock(hashtext('it8417:S1:agency_listings'));

-- Refuse to touch a table or materialized view that happens to have the view's name.
DO $s1_views$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_class
        WHERE oid = to_regclass('agency_listings.v_listing_activity') AND relkind <> 'v'
    ) THEN
        RAISE EXCEPTION 'agency_listings.v_listing_activity exists and is not a view. Review before changing it';
    END IF;
END
$s1_views$;

-- One row per listing: the property, its agent and the listing price, plus the number of
-- viewings and offers from agency_listings.viewing (a LEFT JOIN keeps listings with no viewings).
-- security_invoker: whoever queries the view needs SELECT on the base tables, so the view
-- can never expose more than the tables themselves. Contact details and internal notes are
-- left out on purpose.
CREATE OR REPLACE VIEW agency_listings.v_listing_activity
WITH (security_invoker = true) AS
SELECT
    l.listing_id,
    p.property_id,
    p.address,
    p.city,
    a.full_name                                  AS agent_name,
    l.status                                     AS listing_status,
    l.asking_price,
    count(v.viewing_id)                          AS viewings,
    count(v.viewing_id) FILTER (WHERE v.offer_made) AS offers,
    max(v.offered_price)                         AS highest_offer,
    max(v.viewing_date)                          AS last_viewing
FROM agency_listings.listing AS l
JOIN agency_listings.property AS p ON p.property_id = l.property_id
JOIN agency_listings.agent AS a ON a.agent_id = l.agent_id
LEFT JOIN agency_listings.viewing AS v ON v.listing_id = l.listing_id
GROUP BY l.listing_id, p.property_id, a.agent_id;

COMMENT ON VIEW agency_listings.v_listing_activity IS
    'S1: one row per listing with property, agent, price, viewings and offers (Operational page).';

COMMIT;

-- Check: one row per listing, and the totals equal the viewing table.
-- SELECT count(*) AS listings, sum(viewings) AS viewings, sum(offers) AS offers
-- FROM agency_listings.v_listing_activity;
