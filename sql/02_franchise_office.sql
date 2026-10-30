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
SELECT pg_advisory_xact_lock(hashtext('it8417:S1:franchise_office'));
CREATE SCHEMA IF NOT EXISTS franchise_office;

-- Raw TEXT price/date/offer fields deliberately retain ETL test formats.
-- No positive-duration CHECK on showing: row 3004 must retain -15.
-- unit.agent_name is denormalized TEXT. realtor has no operational FK.
-- Bronze orphan 3999/unit 9999 and identical-PK duplicates belong to S2, not here.

CREATE TABLE IF NOT EXISTS franchise_office.realtor (
    realtor_id BIGINT NOT NULL,
    realtor_name TEXT NOT NULL,
    work_email TEXT,
    mobile TEXT,
    branch_name TEXT,
    license_id TEXT,
    private_memo TEXT,
    desk_location TEXT,
    CONSTRAINT realtor_pkey PRIMARY KEY (realtor_id),
    CONSTRAINT realtor_work_email_key UNIQUE (work_email),
    CONSTRAINT realtor_name_nonblank CHECK (btrim(realtor_name) <> '')
);

CREATE TABLE IF NOT EXISTS franchise_office.unit (
    unit_id BIGINT NOT NULL,
    street_address TEXT NOT NULL,
    city TEXT NOT NULL,
    property_type TEXT,
    bedrooms INTEGER,
    area_sqm NUMERIC(10,2),
    asking_price TEXT NOT NULL,
    agent_name TEXT NOT NULL,
    description TEXT NOT NULL,
    unit_status TEXT,
    mls_internal_code TEXT,
    owner_private_notes TEXT,
    CONSTRAINT unit_pkey PRIMARY KEY (unit_id),
    CONSTRAINT unit_address_nonblank CHECK (btrim(street_address) <> ''),
    CONSTRAINT unit_city_nonblank CHECK (btrim(city) <> ''),
    CONSTRAINT unit_agent_nonblank CHECK (btrim(agent_name) <> ''),
    CONSTRAINT unit_description_nonblank CHECK (btrim(description) <> ''),
    CONSTRAINT unit_bedrooms_nonnegative CHECK (bedrooms >= 0),
    CONSTRAINT unit_area_positive CHECK (area_sqm > 0),
    CONSTRAINT unit_status_valid CHECK (unit_status IN ('Available', 'Sold', 'Withdrawn'))
);

CREATE TABLE IF NOT EXISTS franchise_office.prospect (
    prospect_id BIGINT NOT NULL,
    prospect_name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    preferred_area TEXT,
    max_budget NUMERIC(12,2),
    lead_status TEXT,
    staff_private_memo TEXT,
    desk_callback_note TEXT,
    CONSTRAINT prospect_pkey PRIMARY KEY (prospect_id),
    CONSTRAINT prospect_name_nonblank CHECK (btrim(prospect_name) <> ''),
    CONSTRAINT prospect_budget_positive CHECK (max_budget > 0),
    CONSTRAINT prospect_status_valid CHECK (lead_status IN ('New', 'Interested', 'Inactive'))
);

CREATE TABLE IF NOT EXISTS franchise_office.showing (
    showing_id BIGINT NOT NULL,
    unit_id BIGINT NOT NULL,
    prospect_id BIGINT,
    shown_at TEXT NOT NULL,
    duration_minutes INTEGER,
    offer_made TEXT,
    price_at_viewing NUMERIC(12,2),
    showing_status TEXT,
    internal_route_code TEXT,
    staff_private_notes TEXT,
    CONSTRAINT showing_pkey PRIMARY KEY (showing_id),
    CONSTRAINT showing_unit_id_fkey FOREIGN KEY (unit_id)
        REFERENCES franchise_office.unit (unit_id) ON UPDATE NO ACTION ON DELETE RESTRICT,
    CONSTRAINT showing_prospect_id_fkey FOREIGN KEY (prospect_id)
        REFERENCES franchise_office.prospect (prospect_id) ON UPDATE NO ACTION ON DELETE RESTRICT,
    CONSTRAINT showing_price_positive CHECK (price_at_viewing > 0),
    CONSTRAINT showing_status_valid CHECK (showing_status IN ('Scheduled', 'Completed', 'Cancelled'))
);

-- IF NOT EXISTS is not a migration: reject existing column or PK/FK/unique-key drift.
DO $s1_structure$
DECLARE
    expected record;
    actual text[];
BEGIN
    FOR expected IN SELECT * FROM (VALUES
        ('realtor', ARRAY['realtor_id:bigint:true', 'realtor_name:text:true', 'work_email:text:false', 'mobile:text:false', 'branch_name:text:false', 'license_id:text:false', 'private_memo:text:false', 'desk_location:text:false']::text[]),
        ('unit', ARRAY['unit_id:bigint:true', 'street_address:text:true', 'city:text:true', 'property_type:text:false', 'bedrooms:integer:false', 'area_sqm:numeric(10,2):false', 'asking_price:text:true', 'agent_name:text:true', 'description:text:true', 'unit_status:text:false', 'mls_internal_code:text:false', 'owner_private_notes:text:false']::text[]),
        ('prospect', ARRAY['prospect_id:bigint:true', 'prospect_name:text:true', 'email:text:false', 'phone:text:false', 'preferred_area:text:false', 'max_budget:numeric(12,2):false', 'lead_status:text:false', 'staff_private_memo:text:false', 'desk_callback_note:text:false']::text[]),
        ('showing', ARRAY['showing_id:bigint:true', 'unit_id:bigint:true', 'prospect_id:bigint:false', 'shown_at:text:true', 'duration_minutes:integer:false', 'offer_made:text:false', 'price_at_viewing:numeric(12,2):false', 'showing_status:text:false', 'internal_route_code:text:false', 'staff_private_notes:text:false']::text[])
    ) AS spec(table_name, signature)
    LOOP
        SELECT array_agg(a.attname::text || ':' || format_type(a.atttypid, a.atttypmod)
                         || ':' || a.attnotnull::text ORDER BY a.attnum)
          INTO actual FROM pg_attribute a
         WHERE a.attrelid = to_regclass('franchise_office.' || expected.table_name)
           AND a.attnum > 0 AND NOT a.attisdropped;
        IF actual IS DISTINCT FROM expected.signature THEN
            RAISE EXCEPTION 'S1 schema drift: franchise_office.%; inspect and migrate explicitly, no data changed', expected.table_name;
        END IF;
    END LOOP;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'franchise_office.realtor'::regclass AND c.conname = 'realtor_pkey'
           AND c.contype = 'p' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'realtor_id')]::smallint[]
    ) THEN
        RAISE EXCEPTION 'S1 key drift: franchise_office.realtor_pkey; inspect before rerunning';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'franchise_office.realtor'::regclass AND c.conname = 'realtor_work_email_key'
           AND c.contype = 'u' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'work_email')]::smallint[]
    ) THEN
        RAISE EXCEPTION 'S1 key drift: franchise_office.realtor_work_email_key; inspect before rerunning';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'franchise_office.unit'::regclass AND c.conname = 'unit_pkey'
           AND c.contype = 'p' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'unit_id')]::smallint[]
    ) THEN
        RAISE EXCEPTION 'S1 key drift: franchise_office.unit_pkey; inspect before rerunning';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'franchise_office.prospect'::regclass AND c.conname = 'prospect_pkey'
           AND c.contype = 'p' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'prospect_id')]::smallint[]
    ) THEN
        RAISE EXCEPTION 'S1 key drift: franchise_office.prospect_pkey; inspect before rerunning';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'franchise_office.showing'::regclass AND c.conname = 'showing_pkey'
           AND c.contype = 'p' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'showing_id')]::smallint[]
    ) THEN
        RAISE EXCEPTION 'S1 key drift: franchise_office.showing_pkey; inspect before rerunning';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'franchise_office.showing'::regclass AND c.conname = 'showing_unit_id_fkey'
           AND c.contype = 'f' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'unit_id')]::smallint[]
           AND c.confrelid = 'franchise_office.unit'::regclass
           AND c.confkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.confrelid AND attname = 'unit_id')]::smallint[]
           AND c.confupdtype = 'a' AND c.confdeltype = 'r'
    ) THEN
        RAISE EXCEPTION 'S1 key drift: franchise_office.showing_unit_id_fkey; inspect before rerunning';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint c
         WHERE c.conrelid = 'franchise_office.showing'::regclass AND c.conname = 'showing_prospect_id_fkey'
           AND c.contype = 'f' AND c.convalidated AND NOT c.condeferrable
           AND c.conkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.conrelid AND attname = 'prospect_id')]::smallint[]
           AND c.confrelid = 'franchise_office.prospect'::regclass
           AND c.confkey = ARRAY[(SELECT attnum FROM pg_attribute WHERE attrelid = c.confrelid AND attname = 'prospect_id')]::smallint[]
           AND c.confupdtype = 'a' AND c.confdeltype = 'r'
    ) THEN
        RAISE EXCEPTION 'S1 key drift: franchise_office.showing_prospect_id_fkey; inspect before rerunning';
    END IF;
END;
$s1_structure$;

CREATE INDEX IF NOT EXISTS showing_unit_id_idx ON franchise_office.showing (unit_id);
CREATE INDEX IF NOT EXISTS showing_prospect_id_idx ON franchise_office.showing (prospect_id);

-- Temporary seed copies support a full-row collision check, including NULLs.
-- LIKE copies column types/NOT NULL, but intentionally not unique/FK/check constraints.
CREATE TEMP TABLE _s1_seed_realtor_20261030 (LIKE franchise_office.realtor) ON COMMIT DROP;
INSERT INTO _s1_seed_realtor_20261030 (realtor_id, realtor_name, work_email, mobile, branch_name, license_id, private_memo, desk_location) VALUES
    (201, ' SARA  ALI ', 'sara.ali@franchise.example.test', '+973 0000 0101', 'Seef', 'TEST-RERA-0101', 'Fictional duplicate agent; same test licence as 101.', 'S-01'),
    (202, ' OMAR  HASSAN ', 'omar.hassan@franchise.example.test', '+973 0000 0102', 'Juffair', 'TEST-RERA-0102', 'Fictional duplicate agent; same test licence as 102.', 'J-02'),
    (203, 'Khalid Mahmood', 'khalid.mahmood@franchise.example.test', '+973 0000 0203', 'Saar', 'TEST-RERA-0203', 'Fictional franchise villa contact.', 'S-03'),
    (204, 'Reem Salman', 'reem.salman@franchise.example.test', NULL, 'Amwaj', 'TEST-RERA-0204', 'Optional mobile deliberately missing.', 'A-04'),
    (205, 'Nasser Adel', 'nasser.adel@franchise.example.test', '+973 0000 0205', 'Diyar Al Muharraq', 'TEST-RERA-0205', 'Fictional franchise apartment contact.', 'D-05');
INSERT INTO franchise_office.realtor (realtor_id, realtor_name, work_email, mobile, branch_name, license_id, private_memo, desk_location)
    SELECT realtor_id, realtor_name, work_email, mobile, branch_name, license_id, private_memo, desk_location FROM _s1_seed_realtor_20261030
    ON CONFLICT (realtor_id) DO NOTHING;

CREATE TEMP TABLE _s1_seed_unit_20261030 (LIKE franchise_office.unit) ON COMMIT DROP;
INSERT INTO _s1_seed_unit_20261030 (unit_id, street_address, city, property_type, bedrooms, area_sqm, asking_price, agent_name, description, unit_status, mls_internal_code, owner_private_notes) VALUES
    (2001, 'building 12 road 3801 seef', 'Seef', 'apartment', 2, 118.5, '85000', 'sara ali', 'This Seef apartment has two bedrooms and a shaded balcony beside the living room. Covered parking and a shared gym are available in the building. It is the same fictional property as agency property 1001.', 'Available', 'FR-U-2001', 'Fictional owner prefers afternoon calls.'),
    (2002, 'apt 4 building 88 juffair', 'Juffair', 'Apartment', 2, 125, '85,000', 'Omar Hassan', 'This Juffair apartment offers two bedrooms and a separate kitchen. A lift serves the building and one parking space is allocated to the home. It is the same fictional property as agency property 1002.', 'Available', 'FR-U-2002', 'Fictional access key held at office.'),
    (2003, 'villa 7 rd 402 saar', 'Saar', 'villa', 3, 180, 'BHD 85000', 'Khalid Mahmood', 'This three-bedroom Saar villa has a private courtyard and a covered carport. Its family lounge connects to a closed kitchen on the ground floor. It is the same fictional property as agency property 1003.', 'Available', 'FR-U-2003', 'Fictional owner requests shoe covers.'),
    (2004, 'Flat 6, Bldg 340, Road 5711, Amwaj', 'Amwaj Islands', 'Apartment', 2, 132, '', 'Reem Salman', 'This two-bedroom Amwaj apartment overlooks a landscaped courtyard. The living room opens onto a balcony and the kitchen has fitted cupboards. The raw asking price is missing from this fictional source record.', 'Available', 'FR-U-2004', 'Fictional price confirmation pending.'),
    (2005, 'Flat 11, Bldg 76, Road 6204, Diyar Al Muharraq', 'Diyar Al Muharraq', 'Apartment', 3, NULL, '95000', 'Nasser Adel', 'This three-bedroom apartment in Diyar Al Muharraq has a separate dining area and a laundry room. Residents have access to shaded parking and a shared play area. The floor area is awaiting measurement in this fictional source record.', 'Available', 'FR-U-2005', 'Fictional floor plan requested.');
INSERT INTO franchise_office.unit (unit_id, street_address, city, property_type, bedrooms, area_sqm, asking_price, agent_name, description, unit_status, mls_internal_code, owner_private_notes)
    SELECT unit_id, street_address, city, property_type, bedrooms, area_sqm, asking_price, agent_name, description, unit_status, mls_internal_code, owner_private_notes FROM _s1_seed_unit_20261030
    ON CONFLICT (unit_id) DO NOTHING;

CREATE TEMP TABLE _s1_seed_prospect_20261030 (LIKE franchise_office.prospect) ON COMMIT DROP;
INSERT INTO _s1_seed_prospect_20261030 (prospect_id, prospect_name, email, phone, preferred_area, max_budget, lead_status, staff_private_memo, desk_callback_note) VALUES
    (601, 'Abdulla Saleh', 'abdulla.saleh@buyers.example.test', '+973 0000 0601', 'Seef', 90000, 'Interested', 'Fictional lead; prefers balcony.', 'Call after 16:00.'),
    (602, 'Huda Ibrahim', 'huda.ibrahim@buyers.example.test', '+973 0000 0602', 'Juffair', 90000, 'Interested', 'Fictional lead; needs parking.', 'Send floor plan.'),
    (603, 'Faisal Ahmed', 'faisal.ahmed@buyers.example.test', '+973 0000 0603', 'Saar', 95000, 'Interested', 'Fictional lead; courtyard required.', 'Arrange family visit.'),
    (604, 'Dana Khalid', 'dana.khalid@buyers.example.test', NULL, 'Amwaj Islands', 110000, 'Interested', 'Optional phone deliberately missing.', 'Use fictional email.'),
    (605, 'Aisha Nasser', 'aisha.nasser@buyers.example.test', '+973 0000 0605', 'Diyar Al Muharraq', 100000, 'New', 'Fictional lead; area confirmation required.', 'Confirm appointment.');
INSERT INTO franchise_office.prospect (prospect_id, prospect_name, email, phone, preferred_area, max_budget, lead_status, staff_private_memo, desk_callback_note)
    SELECT prospect_id, prospect_name, email, phone, preferred_area, max_budget, lead_status, staff_private_memo, desk_callback_note FROM _s1_seed_prospect_20261030
    ON CONFLICT (prospect_id) DO NOTHING;

CREATE TEMP TABLE _s1_seed_showing_20261030 (LIKE franchise_office.showing) ON COMMIT DROP;
INSERT INTO _s1_seed_showing_20261030 (showing_id, unit_id, prospect_id, shown_at, duration_minutes, offer_made, price_at_viewing, showing_status, internal_route_code, staff_private_notes) VALUES
    (3001, 2001, 601, '2026-10-30', 30, 'Y', 85000, 'Completed', 'ROUTE-SEEF', 'Fictional source fixture; offer recorded.'),
    (3002, 2002, 602, '30/10/2026', 40, 'yes', 85000, 'Completed', 'ROUTE-JUFFAIR', 'Fictional source fixture; offer recorded.'),
    (3003, 2003, 603, '2026-10-31', 45, '1', 85000, 'Completed', 'ROUTE-SAAR', 'Fictional source fixture; offer recorded.'),
    (3004, 2004, 604, '31/10/2026', -15, 'TRUE', 105000, 'Completed', 'ROUTE-AMWAJ', 'Intentional negative duration; snapshot price known although current raw price is missing.'),
    (3005, 2005, 605, '2026-11-01', NULL, 'N', 95000, 'Scheduled', 'ROUTE-DIYAR', 'Fictional scheduled fixture; no offer or completed duration.');
INSERT INTO franchise_office.showing (showing_id, unit_id, prospect_id, shown_at, duration_minutes, offer_made, price_at_viewing, showing_status, internal_route_code, staff_private_notes)
    SELECT showing_id, unit_id, prospect_id, shown_at, duration_minutes, offer_made, price_at_viewing, showing_status, internal_route_code, staff_private_notes FROM _s1_seed_showing_20261030
    ON CONFLICT (showing_id) DO NOTHING;

-- Never silently accept a conflicting PK, even if another writer races the insert.
DO $s1_seed_check$
BEGIN
    IF EXISTS (
        SELECT 1 FROM _s1_seed_realtor_20261030 s
        LEFT JOIN franchise_office.realtor t USING (realtor_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 seed collision in franchise_office.realtor; existing values preserved, review seed IDs';
    END IF;
    IF EXISTS (
        SELECT 1 FROM _s1_seed_unit_20261030 s
        LEFT JOIN franchise_office.unit t USING (unit_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 seed collision in franchise_office.unit; existing values preserved, review seed IDs';
    END IF;
    IF EXISTS (
        SELECT 1 FROM _s1_seed_prospect_20261030 s
        LEFT JOIN franchise_office.prospect t USING (prospect_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 seed collision in franchise_office.prospect; existing values preserved, review seed IDs';
    END IF;
    IF EXISTS (
        SELECT 1 FROM _s1_seed_showing_20261030 s
        LEFT JOIN franchise_office.showing t USING (showing_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 seed collision in franchise_office.showing; existing values preserved, review seed IDs';
    END IF;
END;
$s1_seed_check$;
COMMIT;

-- Visible completion evidence; expected fixture counts on an empty schema are noted below.
SELECT 'franchise_office.realtor' AS table_name, count(*) AS row_count FROM franchise_office.realtor -- fixture: 5
UNION ALL
SELECT 'franchise_office.unit' AS table_name, count(*) AS row_count FROM franchise_office.unit -- fixture: 5
UNION ALL
SELECT 'franchise_office.prospect' AS table_name, count(*) AS row_count FROM franchise_office.prospect -- fixture: 5
UNION ALL
SELECT 'franchise_office.showing' AS table_name, count(*) AS row_count FROM franchise_office.showing -- fixture: 5
ORDER BY table_name;
