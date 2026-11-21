-- IT8417 Week 2 / Ammar (S1) / views over the operational schemas (Week 2 Task 2).
-- 1. agency_listings.v_listing_activity: one row per listing with its viewings and offers.
--    Shown on app/pages/1_Operational.py (Task 4).
-- 2. agency_listings.v_monthly_viewing_comparison: viewing volumes per month in
--    agency_listings.viewing versus franchise_office.showing (cross-schema).
-- The CRUD scripts are sql/04_crud_agency.sql and sql/05_crud_franchise.sql.
-- Run this file as one transaction. Additive only: it creates or replaces views and never
-- changes table data, keys, RLS or grants.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SELECT pg_advisory_xact_lock(hashtext('it8417:S1:agency_listings'));

-- Refuse to touch a table or materialized view that happens to have a view's name.
DO $s1_views$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_class
        WHERE oid IN (to_regclass('agency_listings.v_listing_activity'),
                      to_regclass('agency_listings.v_monthly_viewing_comparison'))
          AND relkind <> 'v'
    ) THEN
        RAISE EXCEPTION 'A view name in sql/06_views.sql is used by a table. Review before changing it';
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

-- One row per calendar month: how many viewings agency_listings recorded and how many
-- showings franchise_office recorded, with offers, distinct properties/units and running
-- totals. Each schema is aggregated on its own first (the CTEs), then the two monthly
-- results are matched with a FULL OUTER JOIN, so a month that only one office has still
-- appears (with 0 for the other side).
-- franchise_office stores shown_at and offer_made as TEXT in mixed formats (planted dirty
-- data that stays dirty in the table). The view only reads them, using the day-first rules
-- of S2's staging contract (docs/staging_contract.md, section 8): YYYY-MM-DD as is,
-- DD/MM/YYYY and DD-MM-YYYY reordered to YYYY-MM-DD, "DD Mon YYYY" by its month name;
-- pg_input_is_valid() turns any other text into NULL instead of an error, so such a
-- showing would appear in a row with an empty month. Y/YES/TRUE/T/1 count as an offer.
-- Counts are raw source events: the three agency business duplicates (4001/4002,
-- 4007/4008, 4010/4011) are counted here and removed only in S2's staging layer.
-- security_invoker: whoever queries the view needs SELECT on the base tables.
CREATE OR REPLACE VIEW agency_listings.v_monthly_viewing_comparison
WITH (security_invoker = true) AS
WITH agency_month AS (
    SELECT
        date_trunc('month', v.viewing_date)::date    AS viewing_month,
        count(*)                                     AS viewings,
        count(*) FILTER (WHERE v.offer_made)         AS offers,
        count(DISTINCT l.property_id)                AS properties
    FROM agency_listings.viewing AS v
    JOIN agency_listings.listing AS l ON l.listing_id = v.listing_id
    GROUP BY 1
),
franchise_showing AS (
    SELECT
        s.unit_id,
        upper(btrim(s.offer_made)) IN ('Y', 'YES', 'TRUE', 'T', '1') AS offer_made,
        CASE WHEN pg_input_is_valid(s.iso_text, 'date') THEN s.iso_text::date END AS shown_date
    FROM (
        SELECT
            unit_id,
            offer_made,
            CASE
                WHEN btrim(shown_at) ~ '^\d{4}-\d{1,2}-\d{1,2}$' THEN btrim(shown_at)
                WHEN btrim(shown_at) ~ '^\d{1,2}[/-]\d{1,2}[/-]\d{4}$'
                    THEN regexp_replace(btrim(shown_at), '^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$', '\3-\2-\1')
                WHEN btrim(shown_at) ~ '^\d{1,2} [A-Za-z]{3} \d{4}$' THEN btrim(shown_at)
            END AS iso_text
        FROM franchise_office.showing
    ) AS s
),
franchise_month AS (
    SELECT
        date_trunc('month', f.shown_date::timestamp)::date AS viewing_month,
        count(*)                                     AS showings,
        count(*) FILTER (WHERE f.offer_made)         AS offers,
        count(DISTINCT f.unit_id)                    AS units
    FROM franchise_showing AS f
    GROUP BY 1
)
SELECT
    coalesce(a.viewing_month, f.viewing_month)           AS viewing_month,
    coalesce(a.viewings, 0)                              AS agency_viewings,
    coalesce(f.showings, 0)                              AS franchise_showings,
    coalesce(a.viewings, 0) - coalesce(f.showings, 0)    AS volume_gap,
    coalesce(a.offers, 0)                                AS agency_offers,
    coalesce(f.offers, 0)                                AS franchise_offers,
    coalesce(a.properties, 0)                            AS agency_properties_viewed,
    coalesce(f.units, 0)                                 AS franchise_units_shown,
    sum(coalesce(a.viewings, 0)) OVER by_month           AS agency_running_total,
    sum(coalesce(f.showings, 0)) OVER by_month           AS franchise_running_total
FROM agency_month AS a
FULL OUTER JOIN franchise_month AS f ON f.viewing_month = a.viewing_month
WINDOW by_month AS (ORDER BY coalesce(a.viewing_month, f.viewing_month))
ORDER BY 1;

COMMENT ON VIEW agency_listings.v_monthly_viewing_comparison IS
    'S1: viewings (agency_listings) vs showings (franchise_office) per month, with offers and running totals.';

COMMIT;

-- Checks: one row per listing, and the totals equal the source tables.
-- SELECT count(*) AS listings, sum(viewings) AS viewings, sum(offers) AS offers
-- FROM agency_listings.v_listing_activity;
-- SELECT sum(agency_viewings) AS viewings, sum(franchise_showings) AS showings,
--        count(*) FILTER (WHERE viewing_month IS NULL) AS unreadable_month_rows
-- FROM agency_listings.v_monthly_viewing_comparison;
