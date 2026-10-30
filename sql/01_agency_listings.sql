-- IT8417 Task 3 / S1 Ammar / Appendix H - Real Estate Listings
-- Source contract: docs/schema_design.md (draft f68199e, 2026-10-30).
-- Execute this whole file as one script. PostgreSQL; no psql commands required.
-- Non-destructive: existing rows are never updated or deleted.
-- A column/key drift or a changed seed ID aborts the transaction for review.
-- Fictional teaching fixtures include a simulated timeline through 2026-11-01.
-- Emails use reserved .test domains; 0000 phone numbers and TEST licences are synthetic.
-- No grants, exposed API schemas, RLS settings, extensions or teammate objects are changed.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '60s';
SELECT pg_advisory_xact_lock(hashtext('it8417:S1:agency_listings'));
CREATE SCHEMA IF NOT EXISTS agency_listings;

-- viewing_date is a Bahrain local wall-clock TIMESTAMP (Asia/Bahrain, UTC+03).
-- It intentionally retains the draft type; consumers must attach that timezone.

CREATE TABLE IF NOT EXISTS agency_listings.agent (
    agent_id BIGINT NOT NULL,
    full_name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    office_code TEXT,
    license_number TEXT,
    internal_notes TEXT,
    desk_extension TEXT,
    CONSTRAINT agent_pkey PRIMARY KEY (agent_id),
    CONSTRAINT agent_email_key UNIQUE (email),
    CONSTRAINT agent_name_nonblank CHECK (btrim(full_name) <> '')
);

CREATE TABLE IF NOT EXISTS agency_listings.property (
    property_id BIGINT NOT NULL,
    address TEXT NOT NULL,
    city TEXT NOT NULL,
    property_type TEXT,
    bedrooms INTEGER,
    area_sqm NUMERIC(10,2),
    description TEXT NOT NULL,
    construction_year INTEGER,
    maintenance_notes TEXT,
    internal_reference TEXT,
    CONSTRAINT property_pkey PRIMARY KEY (property_id),
    CONSTRAINT property_address_nonblank CHECK (btrim(address) <> ''),
    CONSTRAINT property_city_nonblank CHECK (btrim(city) <> ''),
    CONSTRAINT property_description_nonblank CHECK (btrim(description) <> ''),
    CONSTRAINT property_bedrooms_nonnegative CHECK (bedrooms >= 0),
    CONSTRAINT property_area_positive CHECK (area_sqm > 0),
    CONSTRAINT property_year_reasonable CHECK (construction_year BETWEEN 1800 AND 2100)
);

CREATE TABLE IF NOT EXISTS agency_listings.listing (
    listing_id BIGINT NOT NULL,
    property_id BIGINT NOT NULL,
    agent_id BIGINT NOT NULL,
    asking_price NUMERIC(12,2) NOT NULL,
    listed_at DATE,
    status TEXT,
    commission_rate NUMERIC(5,2),
    marketing_notes TEXT,
    CONSTRAINT listing_pkey PRIMARY KEY (listing_id),
    CONSTRAINT listing_property_id_fkey FOREIGN KEY (property_id)
        REFERENCES agency_listings.property (property_id) ON UPDATE NO ACTION ON DELETE RESTRICT,
    CONSTRAINT listing_agent_id_fkey FOREIGN KEY (agent_id)
        REFERENCES agency_listings.agent (agent_id) ON UPDATE NO ACTION ON DELETE RESTRICT,
    CONSTRAINT listing_price_positive CHECK (asking_price > 0),
    CONSTRAINT listing_status_valid CHECK (status IN ('Active', 'Sold', 'Withdrawn')),
    CONSTRAINT listing_commission_range CHECK (commission_rate BETWEEN 0 AND 100)
);

CREATE TABLE IF NOT EXISTS agency_listings.viewing (
    viewing_id BIGINT NOT NULL,
    listing_id BIGINT NOT NULL,
    buyer_name TEXT NOT NULL,
    viewing_date TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    duration_minutes INTEGER,
    offer_made BOOLEAN,
    offered_price NUMERIC(12,2),
    viewing_status TEXT,
    staff_comment TEXT,
    internal_followup_code TEXT,
    CONSTRAINT viewing_pkey PRIMARY KEY (viewing_id),
    CONSTRAINT viewing_listing_id_fkey FOREIGN KEY (listing_id)
        REFERENCES agency_listings.listing (listing_id) ON UPDATE NO ACTION ON DELETE RESTRICT,
    CONSTRAINT viewing_buyer_nonblank CHECK (btrim(buyer_name) <> ''),
    CONSTRAINT viewing_duration_positive CHECK (duration_minutes > 0),
    CONSTRAINT viewing_offer_price_positive CHECK (offered_price > 0),
    CONSTRAINT viewing_offer_consistent CHECK (offered_price IS NULL OR offer_made IS TRUE),
    CONSTRAINT viewing_status_valid CHECK (viewing_status IN ('Scheduled', 'Completed', 'Cancelled'))
);

-- IF NOT EXISTS is not a migration: reject existing column or PK/FK/unique-key drift.
DO $s1_structure$
DECLARE
    expected record;
    actual text[];
BEGIN
    FOR expected IN SELECT * FROM (VALUES
        ('agent', ARRAY['agent_id:bigint:true', 'full_name:text:true', 'email:text:false', 'phone:text:false', 'office_code:text:false', 'license_number:text:false', 'internal_notes:text:false', 'desk_extension:text:false']::text[]),
        ('property', ARRAY['property_id:bigint:true', 'address:text:true', 'city:text:true', 'property_type:text:false', 'bedrooms:integer:false', 'area_sqm:numeric(10,2):false', 'description:text:true', 'construction_year:integer:false', 'maintenance_notes:text:false', 'internal_reference:text:false']::text[]),
        ('listing', ARRAY['listing_id:bigint:true', 'property_id:bigint:true', 'agent_id:bigint:true', 'asking_price:numeric(12,2):true', 'listed_at:date:false', 'status:text:false', 'commission_rate:numeric(5,2):false', 'marketing_notes:text:false']::text[]),
        ('viewing', ARRAY['viewing_id:bigint:true', 'listing_id:bigint:true', 'buyer_name:text:true', 'viewing_date:timestamp without time zone:true', 'duration_minutes:integer:false', 'offer_made:boolean:false', 'offered_price:numeric(12,2):false', 'viewing_status:text:false', 'staff_comment:text:false', 'internal_followup_code:text:false']::text[])
    ) AS spec(table_name, signature)
    LOOP
        SELECT array_agg(a.attname::text || ':' || format_type(a.atttypid, a.atttypmod)
                         || ':' || a.attnotnull::text ORDER BY a.attnum)
          INTO actual FROM pg_attribute a
         WHERE a.attrelid = to_regclass('agency_listings.' || expected.table_name)
           AND a.attnum > 0 AND NOT a.attisdropped;
        IF actual IS DISTINCT FROM expected.signature THEN
            RAISE EXCEPTION 'S1 schema drift: agency_listings.%; inspect and migrate explicitly, no data changed', expected.table_name;
        END IF;
    END LOOP;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'agency_listings.agent'::regclass AND c.conname = 'agent_pkey'
           AND c.contype = 'p' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'agent_id')]::smallint[]
    ) THEN
        RAISE EXCEPTION 'S1 key drift: agency_listings.agent_pkey; inspect before rerunning';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'agency_listings.agent'::regclass AND c.conname = 'agent_email_key'
           AND c.contype = 'u' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'email')]::smallint[]
    ) THEN
        RAISE EXCEPTION 'S1 key drift: agency_listings.agent_email_key; inspect before rerunning';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'agency_listings.property'::regclass AND c.conname = 'property_pkey'
           AND c.contype = 'p' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'property_id')]::smallint[]
    ) THEN
        RAISE EXCEPTION 'S1 key drift: agency_listings.property_pkey; inspect before rerunning';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'agency_listings.listing'::regclass AND c.conname = 'listing_pkey'
           AND c.contype = 'p' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'listing_id')]::smallint[]
    ) THEN
        RAISE EXCEPTION 'S1 key drift: agency_listings.listing_pkey; inspect before rerunning';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'agency_listings.listing'::regclass AND c.conname = 'listing_property_id_fkey'
           AND c.contype = 'f' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'property_id')]::smallint[]
           AND c.confrelid = 'agency_listings.property'::regclass
           AND c.confkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.confrelid AND attname = 'property_id')]::smallint[]
           AND c.confupdtype = 'a' AND c.confdeltype = 'r'
    ) THEN
        RAISE EXCEPTION 'S1 key drift: agency_listings.listing_property_id_fkey; inspect before rerunning';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'agency_listings.listing'::regclass AND c.conname = 'listing_agent_id_fkey'
           AND c.contype = 'f' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'agent_id')]::smallint[]
           AND c.confrelid = 'agency_listings.agent'::regclass
           AND c.confkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.confrelid AND attname = 'agent_id')]::smallint[]
           AND c.confupdtype = 'a' AND c.confdeltype = 'r'
    ) THEN
        RAISE EXCEPTION 'S1 key drift: agency_listings.listing_agent_id_fkey; inspect before rerunning';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'agency_listings.viewing'::regclass AND c.conname = 'viewing_pkey'
           AND c.contype = 'p' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'viewing_id')]::smallint[]
    ) THEN
        RAISE EXCEPTION 'S1 key drift: agency_listings.viewing_pkey; inspect before rerunning';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'agency_listings.viewing'::regclass AND c.conname = 'viewing_listing_id_fkey'
           AND c.contype = 'f' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'listing_id')]::smallint[]
           AND c.confrelid = 'agency_listings.listing'::regclass
           AND c.confkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.confrelid AND attname = 'listing_id')]::smallint[]
           AND c.confupdtype = 'a' AND c.confdeltype = 'r'
    ) THEN
        RAISE EXCEPTION 'S1 key drift: agency_listings.viewing_listing_id_fkey; inspect before rerunning';
    END IF;
END;
$s1_structure$;

CREATE INDEX IF NOT EXISTS listing_property_id_idx ON agency_listings.listing (property_id);
CREATE INDEX IF NOT EXISTS listing_agent_id_idx ON agency_listings.listing (agent_id);
CREATE INDEX IF NOT EXISTS viewing_listing_id_idx ON agency_listings.viewing (listing_id);

-- Temporary seed copies support a full-row collision check, including NULLs.
-- LIKE copies column types/NOT NULL, but intentionally not unique/FK/check constraints.
CREATE TEMP TABLE _s1_seed_agent_20261030 (LIKE agency_listings.agent) ON COMMIT DROP;
INSERT INTO _s1_seed_agent_20261030 (agent_id, full_name, email, phone, office_code, license_number, internal_notes, desk_extension) VALUES
    (101, 'Sara Ali', 'sara.ali@agency.example.test', '+973 0000 0101', 'SEEF', 'TEST-RERA-0101', 'Fictional training agent; Seef desk.', '101'),
    (102, 'Omar Hassan', 'omar.hassan@agency.example.test', '+973 0000 0102', 'JUFFAIR', 'TEST-RERA-0102', 'Fictional training agent; Juffair desk.', '102'),
    (103, 'Fatima Saleh', 'fatima.saleh@agency.example.test', '+973 0000 0103', 'SAAR', 'TEST-RERA-0103', 'Fictional training agent; villa specialist.', '103'),
    (104, 'Yusuf Kareem', 'yusuf.kareem@agency.example.test', '+973 0000 0104', 'HIDD', 'TEST-RERA-0104', 'Fictional training agent; family homes.', '104'),
    (105, 'Noor Ahmed', 'noor.ahmed@agency.example.test', NULL, 'RIFFA', 'TEST-RERA-0105', 'Optional phone deliberately missing.', '105');
INSERT INTO agency_listings.agent (agent_id, full_name, email, phone, office_code, license_number, internal_notes, desk_extension)
    SELECT agent_id, full_name, email, phone, office_code, license_number, internal_notes, desk_extension FROM _s1_seed_agent_20261030
    ON CONFLICT (agent_id) DO NOTHING;

CREATE TEMP TABLE _s1_seed_property_20261030 (LIKE agency_listings.property) ON COMMIT DROP;
INSERT INTO _s1_seed_property_20261030 (property_id, address, city, property_type, bedrooms, area_sqm, description, construction_year, maintenance_notes, internal_reference) VALUES
    (1001, 'Bldg 12, Road 3801, Seef', 'Seef', 'Apartment', 2, 118.5, 'This bright two-bedroom apartment in Seef has an open living area and a shaded balcony. Residents have access to covered parking and a shared gym. Shops and cafes are within a short walk.', 2018, 'Fictional annual AC inspection.', 'AG-P-1001'),
    (1002, 'Flat 4, Bldg 88, Juffair', 'Juffair', 'Apartment', 2, 125, 'This two-bedroom Juffair apartment has a separate kitchen and a generous dining space. Large windows bring natural light into the living room. The building provides a lift and one allocated parking space.', 2017, 'Fictional lift service schedule.', 'AG-P-1002'),
    (1003, 'Villa 7, Road 402, Saar', 'Saar', 'Villa', 3, 180, 'This compact three-bedroom villa in Saar opens onto a private courtyard. The ground floor includes a family lounge and a closed kitchen. A covered carport and nearby schools make it suitable for a small family.', 2012, 'Fictional courtyard repaint planned.', 'AG-P-1003'),
    (1004, 'House 19, Road 1120, Hidd', 'Hidd', 'Townhouse', 3, 210, 'This three-bedroom townhouse in Hidd has a quiet study and a roof terrace. The main bedroom includes an ensuite bathroom and built-in storage. Local shops and the waterfront are a short drive away.', 2019, 'Fictional roof inspection booked.', 'AG-P-1004'),
    (1005, 'Flat 8, Bldg 220, Road 1515, Riffa', 'Riffa', 'Apartment', NULL, 140, 'This spacious Riffa apartment has a flexible room layout and a separate kitchen. A wide balcony overlooks a residential street. The bedroom count is awaiting confirmation in this fictional source record.', 2020, 'Fictional room survey pending.', 'AG-P-1005');
INSERT INTO agency_listings.property (property_id, address, city, property_type, bedrooms, area_sqm, description, construction_year, maintenance_notes, internal_reference)
    SELECT property_id, address, city, property_type, bedrooms, area_sqm, description, construction_year, maintenance_notes, internal_reference FROM _s1_seed_property_20261030
    ON CONFLICT (property_id) DO NOTHING;

CREATE TEMP TABLE _s1_seed_listing_20261030 (LIKE agency_listings.listing) ON COMMIT DROP;
INSERT INTO _s1_seed_listing_20261030 (listing_id, property_id, agent_id, asking_price, listed_at, status, commission_rate, marketing_notes) VALUES
    (501, 1001, 101, 85000, '2026-10-20', 'Active', 2, 'Fictional Seef launch campaign.'),
    (502, 1002, 102, 85000, '2026-10-21', 'Active', 2, 'Fictional weekend appointments.'),
    (503, 1003, 103, 85000, '2026-10-22', 'Active', 2.5, 'Fictional family-home brochure.'),
    (504, 1004, 104, 115000, '2026-10-23', 'Active', 2, 'Fictional terrace photography.'),
    (505, 1005, 105, 95000, '2026-10-24', 'Active', 1.5, 'Fictional survey follow-up.');
INSERT INTO agency_listings.listing (listing_id, property_id, agent_id, asking_price, listed_at, status, commission_rate, marketing_notes)
    SELECT listing_id, property_id, agent_id, asking_price, listed_at, status, commission_rate, marketing_notes FROM _s1_seed_listing_20261030
    ON CONFLICT (listing_id) DO NOTHING;

CREATE TEMP TABLE _s1_seed_viewing_20261030 (LIKE agency_listings.viewing) ON COMMIT DROP;
INSERT INTO _s1_seed_viewing_20261030 (viewing_id, listing_id, buyer_name, viewing_date, duration_minutes, offer_made, offered_price, viewing_status, staff_comment, internal_followup_code) VALUES
    (4001, 501, 'Ali Ahmed', '2026-10-30 14:00:00', 30, TRUE, 82000, 'Completed', 'Fictional event duplicated for ETL test.', 'FOLLOW-501'),
    (4002, 501, 'Ali Ahmed', '2026-10-30 14:00:00', 30, TRUE, 82000, 'Completed', 'Fictional event duplicated for ETL test.', 'FOLLOW-501'),
    (4003, 502, 'Mariam Jaber', '2026-10-30 16:00:00', 40, TRUE, 83500, 'Completed', 'Fictional buyer requested documents.', 'FOLLOW-502'),
    (4004, 503, 'Hassan Yousif', '2026-10-31 10:00:00', 45, TRUE, 83000, 'Completed', 'Fictional courtyard inspection.', 'FOLLOW-503'),
    (4005, 504, 'Laila Nasser', '2026-10-31 11:00:00', NULL, FALSE, NULL, 'Cancelled', 'Fictional appointment cancelled before arrival.', 'FOLLOW-504'),
    (4006, 505, 'Zainab Khalil', '2026-11-01 11:00:00', NULL, FALSE, NULL, 'Scheduled', 'Fictional appointment awaiting room survey.', 'FOLLOW-505');
INSERT INTO agency_listings.viewing (viewing_id, listing_id, buyer_name, viewing_date, duration_minutes, offer_made, offered_price, viewing_status, staff_comment, internal_followup_code)
    SELECT viewing_id, listing_id, buyer_name, viewing_date, duration_minutes, offer_made, offered_price, viewing_status, staff_comment, internal_followup_code FROM _s1_seed_viewing_20261030
    ON CONFLICT (viewing_id) DO NOTHING;

-- Never silently accept a conflicting PK, even if another writer races the insert.
DO $s1_seed_check$
BEGIN
    IF EXISTS (
        SELECT 1 FROM _s1_seed_agent_20261030 s
        LEFT JOIN agency_listings.agent t USING (agent_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 seed collision in agency_listings.agent; existing values preserved, review seed IDs';
    END IF;
    IF EXISTS (
        SELECT 1 FROM _s1_seed_property_20261030 s
        LEFT JOIN agency_listings.property t USING (property_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 seed collision in agency_listings.property; existing values preserved, review seed IDs';
    END IF;
    IF EXISTS (
        SELECT 1 FROM _s1_seed_listing_20261030 s
        LEFT JOIN agency_listings.listing t USING (listing_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 seed collision in agency_listings.listing; existing values preserved, review seed IDs';
    END IF;
    IF EXISTS (
        SELECT 1 FROM _s1_seed_viewing_20261030 s
        LEFT JOIN agency_listings.viewing t USING (viewing_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 seed collision in agency_listings.viewing; existing values preserved, review seed IDs';
    END IF;
END;
$s1_seed_check$;
COMMIT;

-- Visible completion evidence; expected fixture counts on an empty schema are noted below.
SELECT 'agency_listings.agent' AS table_name, count(*) AS row_count FROM agency_listings.agent -- fixture: 5
UNION ALL
SELECT 'agency_listings.property' AS table_name, count(*) AS row_count FROM agency_listings.property -- fixture: 5
UNION ALL
SELECT 'agency_listings.listing' AS table_name, count(*) AS row_count FROM agency_listings.listing -- fixture: 5
UNION ALL
SELECT 'agency_listings.viewing' AS table_name, count(*) AS row_count FROM agency_listings.viewing -- fixture: 6
ORDER BY table_name;
