-- IT8417 Week 2 / Ammar (S1) / Task 1, due 17 November 2026.
-- Run 01_agency_listings.sql and 02_franchise_office.sql first on a new database.
-- Then run this WHOLE file, followed by 03_verify_operational.sql.
-- Additive fixtures only: no UPDATE, DELETE, DROP, TRUNCATE or schema migration.
-- All people, contacts, licences, addresses and events are fictional teaching data.
-- IDs/columns/types and all 41 Week 1 rows are preserved. A changed expansion ID
-- fails atomically instead of overwriting somebody else's data. Reruns add no rows.
-- Text prices/dates/booleans and invalid franchise durations stay raw for S2.
-- Matching rules: docs/staging_contract.md sections 3 and 8; no staging is built here.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '60s';
SELECT pg_advisory_xact_lock(hashtext('it8417:S1:agency_listings'));
SELECT pg_advisory_xact_lock(hashtext('it8417:S1:franchise_office'));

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

-- agency_listings.agent: 10 additional rows.
CREATE TEMP TABLE _s1_w2_agent (LIKE agency_listings.agent) ON COMMIT DROP;
INSERT INTO _s1_w2_agent (agent_id, full_name, email, phone, office_code, license_number, internal_notes, desk_extension) VALUES
    (106, 'Hamad Nasser', 'hamad.nasser@agency.example.test', '+973 0000 0106', 'AMWAJ-ISLANDS', 'TEST-RERA-0106', 'Fictional Week 2 teaching contact.', '106'),
    (107, 'Layla Faris', 'layla.faris@agency.example.test', '+973 0000 0107', 'JANABIYAH', 'TEST-RERA-0107', 'Fictional Week 2 teaching contact.', '107'),
    (108, 'Ahmed Jameel', 'ahmed.jameel@agency.example.test', '+973 0000 0108', 'MANAMA', 'TEST-RERA-0108', 'Fictional Week 2 teaching contact.', '108'),
    (109, 'Zainab Abbas', 'zainab.abbas@agency.example.test', '+973 0000 0109', 'HIDD', 'TEST-RERA-0109', 'Fictional Week 2 teaching contact.', '109'),
    (110, 'Khalifa Ebrahim', 'khalifa.ebrahim@agency.example.test', NULL, 'BUSAITEEN', 'TEST-RERA-0110', 'Fictional Week 2 teaching contact.', '110'),
    (111, 'Mariam Tariq', 'mariam.tariq@agency.example.test', '+973 0000 0111', 'SAAR', 'TEST-RERA-0111', 'Fictional Week 2 teaching contact.', '111'),
    (112, 'Ali Basheer', 'ali.basheer@agency.example.test', '+973 0000 0112', 'ISA-TOWN', 'TEST-RERA-0112', 'Fictional Week 2 teaching contact.', '112'),
    (113, 'Dana Fawzi', 'dana.fawzi@agency.example.test', '+973 0000 0113', 'SANAD', 'TEST-RERA-0113', 'Fictional Week 2 teaching contact.', '113'),
    (114, 'Salma Yusuf', 'salma.yusuf@agency.example.test', NULL, 'MUHARRAQ', 'TEST-RERA-0114', 'Fictional Week 2 teaching contact.', '114'),
    (115, 'Hassan Nabil', 'hassan.nabil@agency.example.test', '+973 0000 0115', 'RIFFA', 'TEST-RERA-0115', 'Fictional Week 2 teaching contact.', '115');
INSERT INTO agency_listings.agent (agent_id, full_name, email, phone, office_code, license_number, internal_notes, desk_extension)
SELECT agent_id, full_name, email, phone, office_code, license_number, internal_notes, desk_extension FROM _s1_w2_agent
ON CONFLICT (agent_id) DO NOTHING;

-- agency_listings.property: 13 additional rows.
CREATE TEMP TABLE _s1_w2_property (LIKE agency_listings.property) ON COMMIT DROP;
INSERT INTO _s1_w2_property (property_id, address, city, property_type, bedrooms, area_sqm, description, construction_year, maintenance_notes, internal_reference) VALUES
    (1006, 'Flat 9, Bldg 510, Road 5712, Amwaj', 'Amwaj Islands', 'Apartment', 3, 165, 'This three-bedroom Amwaj apartment is a short walk from the beach. A sheltered balcony looks towards the marina and the building has a shared pool. Two covered parking spaces suit a family that commutes by car.', 2016, 'Fictional Week 2 maintenance note.', 'AG-P-1006'),
    (1007, 'Villa 21, Road 1208, Janabiyah', 'Janabiyah', 'Villa', 4, 320, 'This four-bedroom Janabiyah villa has a large private garden with space for outdoor dining. A ground-floor guest room sits beside the family lounge. The enclosed garage and nearby schools make the home practical for a growing family.', 2017, 'Fictional Week 2 maintenance note.', 'AG-P-1007'),
    (1008, 'Bldg 77, Street 25, Block 305, Manama', 'Manama', 'Penthouse', 3, 235, 'This three-bedroom penthouse sits in Manama city centre near offices and restaurants. A roof terrace offers open skyline views without a garden to maintain. A lift, a separate study and two basement parking spaces support city living.', 2018, 'Fictional Week 2 maintenance note.', 'AG-P-1008'),
    (1009, 'Villa 41, Road 1208, Janabiyah', 'Janabiyah', 'Villa', 3, 245, 'This three-bedroom Janabiyah villa has a small walled garden and a shaded entrance. A separate kitchen opens onto a utility yard. It occupies villa 41 on the street and has its own covered carport.', 2019, 'Fictional Week 2 maintenance note.', 'AG-P-1009'),
    (1010, 'House 33, Road 1106, Hidd', 'Hidd', 'Townhouse', 3, 205, 'This three-bedroom Hidd townhouse has a roof terrace and a quiet study. The living room faces a residential lane away from the waterfront. A single garage and a nearby supermarket support everyday errands.', 2020, 'Fictional Week 2 maintenance note.', 'AG-P-1010'),
    (1011, 'Villa 8, Road 1720, Busaiteen', 'Busaiteen', 'Villa', 4, 295, 'This four-bedroom Busaiteen villa has a private pool and a paved courtyard. An upstairs family room separates the bedrooms from the guest lounge. The airport road and a two-car garage suit frequent travellers.', 2021, 'Fictional Week 2 maintenance note.', 'AG-P-1011'),
    (1012, 'Flat 3, Bldg 90, Road 409, Saar', 'Saar', 'Apartment', NULL, 128, 'This Saar apartment has a shaded balcony beside a separate dining room. The bedroom count is deliberately awaiting confirmation in the source record. Covered parking and nearby schools are its main practical features.', 2010, 'Fictional Week 2 maintenance note.', 'AG-P-1012'),
    (1013, 'House 16, Road 803, Isa Town', 'Isa Town', 'Townhouse', 3, 190, 'This three-bedroom Isa Town townhouse has a compact garden and a ground-floor study. The kitchen opens onto a covered utility area. Shops and bus routes are close while one car can park inside the gate.', 2011, 'Fictional Week 2 maintenance note.', 'AG-P-1013'),
    (1014, 'Villa 52, Road 4210, Sanad', 'Sanad', 'Villa', 4, 310, 'This four-bedroom Sanad villa has a broad garden with mature shade trees. A separate majlis gives visitors their own entrance. Two covered parking bays and a large store room suit an extended family.', 2012, 'Fictional Week 2 maintenance note.', 'AG-P-1014'),
    (1015, 'Flat 2, Bldg 61, Road 923, Muharraq', 'Muharraq', 'Apartment', 2, 105, 'This two-bedroom Muharraq apartment sits near the historic market and local cafes. The compact kitchen and enclosed balcony suit a buyer seeking a central location. One allocated parking space is provided without a pool or garden.', 2013, 'Fictional Week 2 maintenance note.', 'AG-P-1015'),
    (1016, 'House 24, Road 1518, Riffa', 'Riffa', 'Townhouse', NULL, 215, 'This Riffa townhouse has a quiet study and a shaded rear courtyard. The bedroom count is intentionally missing until the floor plan is checked. A covered garage and easy school access are the main selling points.', 2014, 'Fictional Week 2 maintenance note.', 'AG-P-1016'),
    (1017, 'Flat 15, Bldg 605, Road 2819, Seef', 'Seef', 'Apartment', 1, 84, 'This one-bedroom Seef apartment overlooks the shopping district from a high floor. A shared gym and a compact balcony suit a single professional. The building has covered parking and no private garden.', 2015, 'Fictional Week 2 maintenance note.', 'AG-P-1017'),
    (1018, 'Villa 63, Road 5907, Diyar Al Muharraq', 'Diyar Al Muharraq', 'Villa', 3, 260, 'This three-bedroom Diyar Al Muharraq villa is near a public beach and walking paths. A private garden sits behind the family lounge. Two covered parking spaces and a separate laundry room suit weekend outdoor living.', 2016, 'Fictional Week 2 maintenance note.', 'AG-P-1018');
INSERT INTO agency_listings.property (property_id, address, city, property_type, bedrooms, area_sqm, description, construction_year, maintenance_notes, internal_reference)
SELECT property_id, address, city, property_type, bedrooms, area_sqm, description, construction_year, maintenance_notes, internal_reference FROM _s1_w2_property
ON CONFLICT (property_id) DO NOTHING;

-- agency_listings.listing: 13 additional rows.
CREATE TEMP TABLE _s1_w2_listing (LIKE agency_listings.listing) ON COMMIT DROP;
INSERT INTO _s1_w2_listing (listing_id, property_id, agent_id, asking_price, listed_at, status, commission_rate, marketing_notes) VALUES
    (506, 1006, 106, 145000, '2026-08-01', 'Active', 2, 'Fictional Week 2 campaign; one listing per property.'),
    (507, 1007, 107, 180000, '2026-08-01', 'Active', 2, 'Fictional Week 2 campaign; one listing per property.'),
    (508, 1008, 108, 210000, '2026-08-01', 'Active', 2, 'Fictional Week 2 campaign; one listing per property.'),
    (509, 1009, 109, 120000, '2026-08-01', 'Active', 2, 'Fictional Week 2 campaign; one listing per property.'),
    (510, 1010, 110, 92000, '2026-08-01', 'Active', 2, 'Fictional Week 2 campaign; one listing per property.'),
    (511, 1011, 111, 135000, '2026-08-01', 'Active', 2, 'Fictional Week 2 campaign; one listing per property.'),
    (512, 1012, 112, 76000, '2026-08-01', 'Active', 2, 'Fictional Week 2 campaign; one listing per property.'),
    (513, 1013, 113, 68000, '2026-08-01', 'Active', 2, 'Fictional Week 2 campaign; one listing per property.'),
    (514, 1014, 114, 155000, '2026-08-01', 'Active', 2, 'Fictional Week 2 campaign; one listing per property.'),
    (515, 1015, 115, 64000, '2026-08-01', 'Active', 2, 'Fictional Week 2 campaign; one listing per property.'),
    (516, 1016, 106, 99000, '2026-08-01', 'Active', 2, 'Fictional Week 2 campaign; one listing per property.'),
    (517, 1017, 107, 88500, '2026-08-01', 'Active', 2, 'Fictional Week 2 campaign; one listing per property.'),
    (518, 1018, 108, 112000, '2026-08-01', 'Active', 2, 'Fictional Week 2 campaign; one listing per property.');
INSERT INTO agency_listings.listing (listing_id, property_id, agent_id, asking_price, listed_at, status, commission_rate, marketing_notes)
SELECT listing_id, property_id, agent_id, asking_price, listed_at, status, commission_rate, marketing_notes FROM _s1_w2_listing
ON CONFLICT (listing_id) DO NOTHING;

-- agency_listings.viewing: 24 additional rows.
CREATE TEMP TABLE _s1_w2_viewing (LIKE agency_listings.viewing) ON COMMIT DROP;
INSERT INTO _s1_w2_viewing (viewing_id, listing_id, buyer_name, viewing_date, duration_minutes, offer_made, offered_price, viewing_status, staff_comment, internal_followup_code) VALUES
    (4007, 506, 'Yasmin Adel', '2026-08-17 10:00:00', 25, TRUE, 143000, 'Completed', 'Fictional Week 2 viewing.', 'W2-4007'),
    (4008, 506, 'Yasmin Adel', '2026-08-17 10:00:00', 25, TRUE, 143000, 'Completed', 'Fictional Week 2 viewing.', 'W2-4007'),
    (4009, 508, 'Rania Majid', '2026-08-25 12:00:00', 35, FALSE, NULL, 'Completed', 'Fictional Week 2 viewing.', 'W2-4009'),
    (4010, 509, 'Nabeel Hasan', '2026-08-29 13:00:00', 40, TRUE, 118000, 'Completed', 'Fictional Week 2 viewing.', 'W2-4010'),
    (4011, 509, 'Nabeel Hasan', '2026-08-29 13:00:00', 40, TRUE, 118000, 'Completed', 'Fictional Week 2 viewing.', 'W2-4010'),
    (4012, 511, 'Basim Jafar', '2026-09-06 15:00:00', 25, FALSE, NULL, 'Completed', 'Fictional Week 2 viewing.', 'W2-4012'),
    (4013, 512, 'Alya Khalil', '2026-09-10 16:00:00', 30, TRUE, 74000, 'Completed', 'Fictional Week 2 viewing.', 'W2-4013'),
    (4014, 513, 'Jamal Rashid', '2026-09-14 10:00:00', 35, FALSE, NULL, 'Completed', 'Fictional Week 2 viewing.', 'W2-4014'),
    (4015, 514, 'Hana Salman', '2026-09-18 11:00:00', 40, FALSE, NULL, 'Completed', 'Fictional Week 2 viewing.', 'W2-4015'),
    (4016, 515, 'Walid Sami', '2026-09-22 12:00:00', NULL, TRUE, 62000, 'Completed', 'Fictional Week 2 viewing.', 'W2-4016'),
    (4017, 516, 'Yasmin Adel', '2026-09-26 13:00:00', 25, FALSE, NULL, 'Completed', 'Fictional Week 2 viewing.', 'W2-4017'),
    (4018, 517, 'Fahad Karim', '2026-09-30 14:00:00', 30, FALSE, NULL, 'Completed', 'Fictional Week 2 viewing.', 'W2-4018'),
    (4019, 518, 'Rania Majid', '2026-10-04 15:00:00', 35, TRUE, 110000, 'Completed', 'Fictional Week 2 viewing.', 'W2-4019'),
    (4020, 506, 'Nabeel Hasan', '2026-10-08 16:00:00', 40, FALSE, NULL, 'Completed', 'Fictional Week 2 viewing.', 'W2-4020'),
    (4021, 507, 'Noura Faraj', '2026-10-12 10:00:00', 45, FALSE, NULL, 'Completed', 'Fictional Week 2 viewing.', 'W2-4021'),
    (4022, 508, 'Basim Jafar', '2026-10-16 11:00:00', 25, TRUE, 208000, 'Completed', 'Fictional Week 2 viewing.', 'W2-4022'),
    (4023, 509, 'Alya Khalil', '2026-10-20 12:00:00', 30, FALSE, NULL, 'Completed', 'Fictional Week 2 viewing.', 'W2-4023'),
    (4024, 510, 'Jamal Rashid', '2026-10-24 13:00:00', 35, FALSE, NULL, 'Completed', 'Fictional Week 2 viewing.', 'W2-4024'),
    (4025, 511, 'Hana Salman', '2026-10-28 14:00:00', 40, TRUE, 133000, 'Completed', 'Fictional Week 2 viewing.', 'W2-4025'),
    (4026, 512, 'Walid Sami', '2026-11-01 15:00:00', 45, FALSE, NULL, 'Completed', 'Fictional Week 2 viewing.', 'W2-4026'),
    (4027, 513, 'Yasmin Adel', '2026-11-05 16:00:00', 25, FALSE, NULL, 'Completed', 'Fictional Week 2 viewing.', 'W2-4027'),
    (4028, 514, 'Fahad Karim', '2026-11-09 10:00:00', 30, TRUE, 153000, 'Completed', 'Fictional Week 2 viewing.', 'W2-4028'),
    (4029, 515, 'Rania Majid', '2026-11-13 11:00:00', 35, FALSE, NULL, 'Completed', 'Fictional Week 2 viewing.', 'W2-4029'),
    (4030, 516, 'Nabeel Hasan', '2026-11-17 12:00:00', 40, FALSE, NULL, 'Completed', 'Fictional Week 2 viewing.', 'W2-4030');
INSERT INTO agency_listings.viewing (viewing_id, listing_id, buyer_name, viewing_date, duration_minutes, offer_made, offered_price, viewing_status, staff_comment, internal_followup_code)
SELECT viewing_id, listing_id, buyer_name, viewing_date, duration_minutes, offer_made, offered_price, viewing_status, staff_comment, internal_followup_code FROM _s1_w2_viewing
ON CONFLICT (viewing_id) DO NOTHING;

-- franchise_office.realtor: 10 additional rows.
CREATE TEMP TABLE _s1_w2_realtor (LIKE franchise_office.realtor) ON COMMIT DROP;
INSERT INTO _s1_w2_realtor (realtor_id, realtor_name, work_email, mobile, branch_name, license_id, private_memo, desk_location) VALUES
    (206, ' HAMAD   NASSER ', 'hamad.nasser@franchise.example.test', '+973 0000 0206', 'Amwaj Islands', 'TEST-RERA-0106', 'Fictional Week 2 teaching contact.', 'W2-206'),
    (207, 'layla faris', 'layla.faris@franchise.example.test', '+973 0000 0207', 'Janabiyah', 'TEST-RERA-0107', 'Fictional Week 2 teaching contact.', 'W2-207'),
    (208, 'Aisha Hani', 'aisha.hani@franchise.example.test', '+973 0000 0208', 'Manama', 'TEST-RERA-0208', 'Fictional Week 2 teaching contact.', 'W2-208'),
    (209, 'Tareq Adel', 'tareq.adel@franchise.example.test', '+973 0000 0209', 'Hidd', 'TEST-RERA-0209', 'Fictional Week 2 teaching contact.', 'W2-209'),
    (210, 'Lina Sami', 'lina.sami@franchise.example.test', NULL, 'Busaiteen', 'TEST-RERA-0210', 'Fictional Week 2 teaching contact.', 'W2-210'),
    (211, 'Salman Hamza', 'salman.hamza@franchise.example.test', '+973 0000 0211', 'Saar', 'TEST-RERA-0211', 'Fictional Week 2 teaching contact.', 'W2-211'),
    (212, 'Huda Rashid', 'huda.rashid@franchise.example.test', '+973 0000 0212', 'Isa Town', 'TEST-RERA-0212', 'Fictional Week 2 teaching contact.', 'W2-212'),
    (213, 'Faisal Qasim', 'faisal.qasim@franchise.example.test', '+973 0000 0213', 'Sanad', 'TEST-RERA-0213', 'Fictional Week 2 teaching contact.', 'W2-213'),
    (214, 'Amna Jawad', 'amna.jawad@franchise.example.test', NULL, 'Muharraq', 'TEST-RERA-0214', 'Fictional Week 2 teaching contact.', 'W2-214'),
    (215, ' HASSAN  NABIL ', 'hassan.nabil@franchise.example.test', '+973 0000 0215', 'Riffa', 'TEST-RERA-0215', 'Fictional Week 2 teaching contact.', 'W2-215');
INSERT INTO franchise_office.realtor (realtor_id, realtor_name, work_email, mobile, branch_name, license_id, private_memo, desk_location)
SELECT realtor_id, realtor_name, work_email, mobile, branch_name, license_id, private_memo, desk_location FROM _s1_w2_realtor
ON CONFLICT (realtor_id) DO NOTHING;

-- franchise_office.unit: 13 additional rows.
CREATE TEMP TABLE _s1_w2_unit (LIKE franchise_office.unit) ON COMMIT DROP;
INSERT INTO _s1_w2_unit (unit_id, street_address, city, property_type, bedrooms, area_sqm, asking_price, agent_name, description, unit_status, mls_internal_code, owner_private_notes) VALUES
    (2006, '  APT 9  BUILDING 510, rd 5712, AMWAJ  ', 'Amwaj Islands', 'apartment', 3, 165, '145,000', 'Hamad Nasser', 'This three-bedroom Amwaj apartment is a short walk from the beach. A sheltered balcony looks towards the marina and the building has a shared pool. Two covered parking spaces suit a family that commutes by car.', 'Available', 'FR-U-2006', 'Fictional Week 2 owner note.'),
    (2007, ' villa 21  rd 1208 JANABIYAH ', 'Janabiyah', 'villa', 4, 320, 'BHD 180000', 'layla faris', 'This four-bedroom Janabiyah villa has a large private garden with space for outdoor dining. A ground-floor guest room sits beside the family lounge. The enclosed garage and nearby schools make the home practical for a growing family.', 'Available', 'FR-U-2007', 'Fictional Week 2 owner note.'),
    (2008, 'building 77, st 25, blk 305, MANAMA', 'Manama', 'penthouse', 3, 235, '210K', 'Aisha Hani', 'This three-bedroom penthouse sits in Manama city centre near offices and restaurants. A roof terrace offers open skyline views without a garden to maintain. A lift, a separate study and two basement parking spaces support city living.', 'Available', 'FR-U-2008', 'Fictional Week 2 owner note.'),
    (2009, 'villa 42 rd 1208 janabiyah', 'Janabiyah', 'villa', 3, 250, 'bhd 120000', 'Tareq Adel', 'This three-bedroom Janabiyah villa occupies villa 42 on a quiet street. Its garden has a covered dining patio and a small lawn. A two-car driveway separates it from neighbouring villa 41.', 'Available', 'FR-U-2009', 'Fictional Week 2 owner note.'),
    (2010, 'Flat 7, Bldg 415, Road 1109, Hidd', 'Hidd', 'Apartment', 2, 119, '92,000', 'Lina Sami', 'This two-bedroom Hidd apartment overlooks a neighbourhood park. A wide balcony and a fitted kitchen suit a small household. Residents have one covered parking space and access to the nearby waterfront.', 'Available', 'FR-U-2010', 'Fictional Week 2 owner note.'),
    (2011, 'Villa 18, Road 1731, Busaiteen', 'Busaiteen', 'Villa', 4, NULL, '135k', 'Salman Hamza', 'This four-bedroom Busaiteen villa has a paved courtyard and a separate guest lounge. The floor area is intentionally awaiting a new measurement. A double garage and airport access suit frequent travellers.', 'Available', 'FR-U-2011', 'Fictional Week 2 owner note.'),
    (2012, 'Flat 14, Bldg 91, Road 410, Saar', 'Saar', 'apartment', NULL, 130, '', 'Huda Rashid', 'This Saar apartment has a separate kitchen and a shaded balcony. The price and bedroom count are deliberately awaiting confirmation. The building provides a lift and one covered parking space near local schools.', 'Available', 'FR-U-2012', 'Fictional Week 2 owner note.'),
    (2013, 'House 17, Road 805, Isa Town', 'Isa Town', 'townhouse', 3, 195, 'BHD 76000', 'Faisal Qasim', 'This three-bedroom Isa Town townhouse has a small garden and a bright study. A covered utility yard sits behind the kitchen. A gated driveway and nearby shops support family errands.', 'Available', 'FR-U-2013', 'Fictional Week 2 owner note.'),
    (2014, 'Flat 5, Bldg 80, Road 4216, Sanad', 'Sanad', 'Apartment', 2, 110, '68K', 'Amna Jawad', 'This two-bedroom Sanad apartment faces a quiet residential road. The living room connects to a balcony and a compact dining area. It offers a lift and one parking bay without a garden.', 'Available', 'FR-U-2014', 'Fictional Week 2 owner note.'),
    (2015, 'Flat 10, Bldg 62, Road 925, Muharraq', 'Muharraq', 'apartment', 2, NULL, '', ' HASSAN  NABIL ', 'This two-bedroom Muharraq apartment sits close to the old market. Its price and floor area are deliberately awaiting confirmation in the source. A small balcony and allocated parking support central city living.', 'Available', 'FR-U-2015', 'Fictional Week 2 owner note.'),
    (2016, 'House 26, Road 1520, Riffa', 'Riffa', 'townhouse', NULL, 220, '99000', 'Aisha Hani', 'This Riffa townhouse opens onto a shaded rear garden. The bedroom count is intentionally missing until a floor plan arrives. A ground-floor study and two covered parking spaces suit a family working from home.', 'Available', 'FR-U-2016', 'Fictional Week 2 owner note.'),
    (2017, 'Flat 16, Bldg 606, Road 2821, Seef', 'Seef', 'Apartment', 1, 86, '88,500', 'Lina Sami', 'This one-bedroom Seef apartment is near offices and shopping streets. A shared gym and a rooftop pool provide recreation without a private garden. A balcony and one basement parking bay complete the home.', 'Available', 'FR-U-2017', 'Fictional Week 2 owner note.'),
    (2018, 'Villa 64, Road 5909, Diyar Al Muharraq', 'Diyar Al Muharraq', 'villa', NULL, 265, 'BHD 112000', ' HASSAN  NABIL ', 'This Diyar Al Muharraq villa has a private garden near beach walking paths. The bedroom count is intentionally awaiting the final floor plan. A separate laundry and two covered parking bays suit an active household.', 'Available', 'FR-U-2018', 'Fictional Week 2 owner note.');
INSERT INTO franchise_office.unit (unit_id, street_address, city, property_type, bedrooms, area_sqm, asking_price, agent_name, description, unit_status, mls_internal_code, owner_private_notes)
SELECT unit_id, street_address, city, property_type, bedrooms, area_sqm, asking_price, agent_name, description, unit_status, mls_internal_code, owner_private_notes FROM _s1_w2_unit
ON CONFLICT (unit_id) DO NOTHING;

-- franchise_office.prospect: 10 additional rows.
CREATE TEMP TABLE _s1_w2_prospect (LIKE franchise_office.prospect) ON COMMIT DROP;
INSERT INTO _s1_w2_prospect (prospect_id, prospect_name, email, phone, preferred_area, max_budget, lead_status, staff_private_memo, desk_callback_note) VALUES
    (606, 'Yasmin Adel', 'yasmin.adel@buyers.example.test', '+973 0000 0606', 'Amwaj Islands', 225000, 'Interested', 'Fictional Week 2 buyer preferences.', 'Contact using the synthetic details only.'),
    (607, 'Fahad Karim', 'fahad.karim@buyers.example.test', '+973 0000 0607', 'Janabiyah', 225000, 'Interested', 'Fictional Week 2 buyer preferences.', 'Contact using the synthetic details only.'),
    (608, 'Rania Majid', 'rania.majid@buyers.example.test', '+973 0000 0608', 'Manama', 225000, 'Interested', 'Fictional Week 2 buyer preferences.', 'Contact using the synthetic details only.'),
    (609, 'Nabeel Hasan', 'nabeel.hasan@buyers.example.test', '+973 0000 0609', 'Hidd', 225000, 'Interested', 'Fictional Week 2 buyer preferences.', 'Contact using the synthetic details only.'),
    (610, 'Noura Faraj', 'noura.faraj@buyers.example.test', NULL, 'Busaiteen', 225000, 'Interested', 'Fictional Week 2 buyer preferences.', 'Contact using the synthetic details only.'),
    (611, 'Basim Jafar', 'basim.jafar@buyers.example.test', '+973 0000 0611', 'Saar', 225000, 'Interested', 'Fictional Week 2 buyer preferences.', 'Contact using the synthetic details only.'),
    (612, 'Alya Khalil', 'alya.khalil@buyers.example.test', '+973 0000 0612', 'Isa Town', 225000, 'Interested', 'Fictional Week 2 buyer preferences.', 'Contact using the synthetic details only.'),
    (613, 'Jamal Rashid', 'jamal.rashid@buyers.example.test', '+973 0000 0613', 'Sanad', 225000, 'Interested', 'Fictional Week 2 buyer preferences.', 'Contact using the synthetic details only.'),
    (614, 'Hana Salman', 'hana.salman@buyers.example.test', NULL, 'Muharraq', 225000, 'Interested', 'Fictional Week 2 buyer preferences.', 'Contact using the synthetic details only.'),
    (615, 'Walid Sami', 'walid.sami@buyers.example.test', '+973 0000 0615', 'Riffa', 225000, 'Interested', 'Fictional Week 2 buyer preferences.', 'Contact using the synthetic details only.');
INSERT INTO franchise_office.prospect (prospect_id, prospect_name, email, phone, preferred_area, max_budget, lead_status, staff_private_memo, desk_callback_note)
SELECT prospect_id, prospect_name, email, phone, preferred_area, max_budget, lead_status, staff_private_memo, desk_callback_note FROM _s1_w2_prospect
ON CONFLICT (prospect_id) DO NOTHING;

-- franchise_office.showing: 25 additional rows.
CREATE TEMP TABLE _s1_w2_showing (LIKE franchise_office.showing) ON COMMIT DROP;
INSERT INTO _s1_w2_showing (showing_id, unit_id, prospect_id, shown_at, duration_minutes, offer_made, price_at_viewing, showing_status, internal_route_code, staff_private_notes) VALUES
    (3006, 2006, 606, '2026-08-18', 25, 'Y', 145000, 'Completed', 'W2-ROUTE-6', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3007, 2007, 607, '21/08/2026', 30, 'Y', 180000, 'Completed', 'W2-ROUTE-7', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3008, 2008, 608, '24-08-2026', 35, 'Y', 210000, 'Completed', 'W2-ROUTE-8', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3009, 2009, 609, '27 Aug 2026', -13, 'yes', 120000, 'Completed', 'W2-ROUTE-9', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3010, 2010, 610, '2026-08-30', 45, 'yes', 92000, 'Completed', 'W2-ROUTE-10', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3011, 2011, 611, '02/09/2026', 25, 'yes', 135000, 'Completed', 'W2-ROUTE-11', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3012, 2012, 612, '05-09-2026', NULL, '1', 98000, 'Completed', 'W2-ROUTE-12', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3013, 2013, 613, '08 Sep 2026', 35, '1', 76000, 'Completed', 'W2-ROUTE-13', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3014, 2014, 614, '2026-09-11', 40, '1', 68000, 'Completed', 'W2-ROUTE-14', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3015, 2015, 615, '14/09/2026', 45, 'TRUE', 79000, 'Completed', 'W2-ROUTE-15', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3016, 2016, 606, '17-09-2026', 25, 'TRUE', 99000, 'Completed', 'W2-ROUTE-16', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3017, 2017, 607, '20 Sep 2026', 30, 'TRUE', 88500, 'Completed', 'W2-ROUTE-17', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3018, 2018, 608, '2026-09-23', -22, 'N', 112000, 'Completed', 'W2-ROUTE-18', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3019, 2006, 606, '26/09/2026', 40, 'N', 145000, 'Completed', 'W2-ROUTE-6', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3020, 2007, 607, '29-09-2026', NULL, 'N', 180000, 'Completed', 'W2-ROUTE-7', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3021, 2008, 608, '02 Oct 2026', 25, 'no', 210000, 'Completed', 'W2-ROUTE-8', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3022, 2009, 609, '2026-10-05', 30, 'no', 120000, 'Completed', 'W2-ROUTE-9', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3023, 2010, 610, '08/10/2026', 35, 'no', 92000, 'Completed', 'W2-ROUTE-10', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3024, 2011, 611, '11-10-2026', -28, '0', 135000, 'Completed', 'W2-ROUTE-11', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3025, 2012, 612, '14 Oct 2026', 45, '0', 98000, 'Completed', 'W2-ROUTE-12', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3026, 2013, 613, '2026-10-17', 25, '0', 76000, 'Completed', 'W2-ROUTE-13', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3027, 2014, 614, '20/10/2026', 30, 'FALSE', 68000, 'Completed', 'W2-ROUTE-14', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3028, 2015, 615, '23-10-2026', 35, 'FALSE', 79000, 'Completed', 'W2-ROUTE-15', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3029, 2016, 606, '26 Oct 2026', 40, 'FALSE', 99000, 'Completed', 'W2-ROUTE-16', 'Fictional Week 2 showing; raw fields intentionally retained.'),
    (3030, 2017, 607, '2026-10-29', 45, 'FALSE', 88500, 'Completed', 'W2-ROUTE-17', 'Fictional Week 2 showing; raw fields intentionally retained.');
INSERT INTO franchise_office.showing (showing_id, unit_id, prospect_id, shown_at, duration_minutes, offer_made, price_at_viewing, showing_status, internal_route_code, staff_private_notes)
SELECT showing_id, unit_id, prospect_id, shown_at, duration_minutes, offer_made, price_at_viewing, showing_status, internal_route_code, staff_private_notes FROM _s1_w2_showing
ON CONFLICT (showing_id) DO NOTHING;

-- Null-safe full-row comparisons detect both pre-existing and racing collisions.
DO $s1_w2_collision$
BEGIN
    IF EXISTS (
        SELECT 1 FROM _s1_w2_agent s LEFT JOIN agency_listings.agent t USING (agent_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 Week 2 seed collision in agency_listings.agent; transaction rolled back, existing data preserved';
    END IF;
    IF EXISTS (
        SELECT 1 FROM _s1_w2_property s LEFT JOIN agency_listings.property t USING (property_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 Week 2 seed collision in agency_listings.property; transaction rolled back, existing data preserved';
    END IF;
    IF EXISTS (
        SELECT 1 FROM _s1_w2_listing s LEFT JOIN agency_listings.listing t USING (listing_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 Week 2 seed collision in agency_listings.listing; transaction rolled back, existing data preserved';
    END IF;
    IF EXISTS (
        SELECT 1 FROM _s1_w2_viewing s LEFT JOIN agency_listings.viewing t USING (viewing_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 Week 2 seed collision in agency_listings.viewing; transaction rolled back, existing data preserved';
    END IF;
    IF EXISTS (
        SELECT 1 FROM _s1_w2_realtor s LEFT JOIN franchise_office.realtor t USING (realtor_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 Week 2 seed collision in franchise_office.realtor; transaction rolled back, existing data preserved';
    END IF;
    IF EXISTS (
        SELECT 1 FROM _s1_w2_unit s LEFT JOIN franchise_office.unit t USING (unit_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 Week 2 seed collision in franchise_office.unit; transaction rolled back, existing data preserved';
    END IF;
    IF EXISTS (
        SELECT 1 FROM _s1_w2_prospect s LEFT JOIN franchise_office.prospect t USING (prospect_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 Week 2 seed collision in franchise_office.prospect; transaction rolled back, existing data preserved';
    END IF;
    IF EXISTS (
        SELECT 1 FROM _s1_w2_showing s LEFT JOIN franchise_office.showing t USING (showing_id)
        WHERE to_jsonb(t) IS DISTINCT FROM to_jsonb(s)
    ) THEN
        RAISE EXCEPTION 'S1 Week 2 seed collision in franchise_office.showing; transaction rolled back, existing data preserved';
    END IF;
END;
$s1_w2_collision$;
COMMIT;

-- Actual source counts, including any additional teammate rows.
SELECT 'agency_listings.agent' AS table_name, count(*) AS row_count FROM agency_listings.agent
UNION ALL
SELECT 'agency_listings.property' AS table_name, count(*) AS row_count FROM agency_listings.property
UNION ALL
SELECT 'agency_listings.listing' AS table_name, count(*) AS row_count FROM agency_listings.listing
UNION ALL
SELECT 'agency_listings.viewing' AS table_name, count(*) AS row_count FROM agency_listings.viewing
UNION ALL
SELECT 'franchise_office.realtor' AS table_name, count(*) AS row_count FROM franchise_office.realtor
UNION ALL
SELECT 'franchise_office.unit' AS table_name, count(*) AS row_count FROM franchise_office.unit
UNION ALL
SELECT 'franchise_office.prospect' AS table_name, count(*) AS row_count FROM franchise_office.prospect
UNION ALL
SELECT 'franchise_office.showing' AS table_name, count(*) AS row_count FROM franchise_office.showing
ORDER BY table_name;
