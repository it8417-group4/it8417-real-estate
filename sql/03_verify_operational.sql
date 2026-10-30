-- IT8417 Task 3 / S1: read-only operational verification.
-- Run after 01 and 02, then again after rerunning both seed scripts.
-- Every non-NULL passed result must be true. Informational catalog rows have
-- passed=NULL and report actual implemented columns/keys for ERD comparison.
-- These checks inspect fixtures; they do not implement or mutate S2's ETL.
WITH
expected_tables(schema_name, table_name) AS (VALUES
    ('agency_listings','agent'), ('agency_listings','property'),
    ('agency_listings','listing'), ('agency_listings','viewing'),
    ('franchise_office','realtor'), ('franchise_office','unit'),
    ('franchise_office','prospect'), ('franchise_office','showing')
),
row_counts(table_name, actual, minimum) AS (
    SELECT 'agency_listings.agent', count(*), 5 FROM agency_listings.agent
    UNION ALL SELECT 'agency_listings.property', count(*), 5 FROM agency_listings.property
    UNION ALL SELECT 'agency_listings.listing', count(*), 5 FROM agency_listings.listing
    UNION ALL SELECT 'agency_listings.viewing', count(*), 6 FROM agency_listings.viewing
    UNION ALL SELECT 'franchise_office.realtor', count(*), 5 FROM franchise_office.realtor
    UNION ALL SELECT 'franchise_office.unit', count(*), 5 FROM franchise_office.unit
    UNION ALL SELECT 'franchise_office.prospect', count(*), 5 FROM franchise_office.prospect
    UNION ALL SELECT 'franchise_office.showing', count(*), 5 FROM franchise_office.showing
),
keys AS (
    SELECT n.nspname || '.' || t.relname AS table_name, c.*
    FROM pg_constraint c
    JOIN pg_class t ON t.oid=c.conrelid
    JOIN pg_namespace n ON n.oid=t.relnamespace
    JOIN expected_tables e ON e.schema_name=n.nspname AND e.table_name=t.relname
),
fk AS (
    SELECT k.table_name AS child_table,
           (SELECT string_agg(a.attname, ',' ORDER BY x.ord)
            FROM unnest(k.conkey) WITH ORDINALITY x(attnum,ord)
            JOIN pg_attribute a ON a.attrelid=k.conrelid AND a.attnum=x.attnum) AS child_columns,
           pn.nspname || '.' || pt.relname AS parent_table,
           (SELECT string_agg(a.attname, ',' ORDER BY x.ord)
            FROM unnest(k.confkey) WITH ORDINALITY x(attnum,ord)
            JOIN pg_attribute a ON a.attrelid=k.confrelid AND a.attnum=x.attnum) AS parent_columns
    FROM keys k
    JOIN pg_class pt ON pt.oid=k.confrelid
    JOIN pg_namespace pn ON pn.oid=pt.relnamespace
    WHERE k.contype='f'
),
expected_fk(child_table,child_columns,parent_table,parent_columns) AS (VALUES
    ('agency_listings.listing','agent_id','agency_listings.agent','agent_id'),
    ('agency_listings.listing','property_id','agency_listings.property','property_id'),
    ('agency_listings.viewing','listing_id','agency_listings.listing','listing_id'),
    ('franchise_office.showing','unit_id','franchise_office.unit','unit_id'),
    ('franchise_office.showing','prospect_id','franchise_office.prospect','prospect_id')
),
drop_columns(schema_name,table_name,column_name) AS (VALUES
    ('agency_listings','agent','internal_notes'), ('agency_listings','agent','desk_extension'),
    ('agency_listings','property','maintenance_notes'), ('agency_listings','property','internal_reference'),
    ('agency_listings','listing','commission_rate'), ('agency_listings','listing','marketing_notes'),
    ('agency_listings','viewing','staff_comment'), ('agency_listings','viewing','internal_followup_code'),
    ('franchise_office','realtor','private_memo'), ('franchise_office','realtor','desk_location'),
    ('franchise_office','unit','mls_internal_code'), ('franchise_office','unit','owner_private_notes'),
    ('franchise_office','showing','internal_route_code'), ('franchise_office','showing','staff_private_notes'),
    ('franchise_office','prospect','staff_private_memo'), ('franchise_office','prospect','desk_callback_note')
),
property_pairs(property_id,unit_id,address,street_address) AS (VALUES
    (1001,2001,'Bldg 12, Road 3801, Seef','building 12 road 3801 seef'),
    (1002,2002,'Flat 4, Bldg 88, Juffair','apt 4 building 88 juffair'),
    (1003,2003,'Villa 7, Road 402, Saar','villa 7 rd 402 saar')
),
agent_pairs(agent_id,realtor_id,unit_id,full_name,realtor_name,agent_name) AS (VALUES
    (101,201,2001,'Sara Ali','SARA  ALI','sara ali'),
    (102,202,2002,'Omar Hassan','OMAR  HASSAN','Omar Hassan')
),
raw_prices(unit_id,asking_price) AS (VALUES
    (2001,'85000'),(2002,'85,000'),(2003,'BHD 85000'),(2004,''),(2005,'95000')
),
raw_events(showing_id,shown_at,offer_made) AS (VALUES
    (3001,'2026-10-30','Y'),(3002,'30/10/2026','yes'),
    (3003,'2026-10-31','1'),(3004,'31/10/2026','TRUE'),(3005,'2026-11-01','N')
),
descriptions AS (
    SELECT description FROM agency_listings.property WHERE property_id BETWEEN 1001 AND 1005
    UNION ALL SELECT description FROM franchise_office.unit WHERE unit_id BETWEEN 2001 AND 2005
),
orphans AS (
    SELECT 'listing.property_id' AS relationship, count(*) AS actual
    FROM agency_listings.listing l LEFT JOIN agency_listings.property p USING(property_id)
    WHERE p.property_id IS NULL
    UNION ALL SELECT 'listing.agent_id',count(*)
    FROM agency_listings.listing l LEFT JOIN agency_listings.agent a USING(agent_id)
    WHERE a.agent_id IS NULL
    UNION ALL SELECT 'viewing.listing_id',count(*)
    FROM agency_listings.viewing v LEFT JOIN agency_listings.listing l USING(listing_id)
    WHERE l.listing_id IS NULL
    UNION ALL SELECT 'showing.unit_id',count(*)
    FROM franchise_office.showing s LEFT JOIN franchise_office.unit u USING(unit_id)
    WHERE u.unit_id IS NULL
    UNION ALL SELECT 'showing.prospect_id',count(*)
    FROM franchise_office.showing s LEFT JOIN franchise_office.prospect p USING(prospect_id)
    WHERE s.prospect_id IS NOT NULL AND p.prospect_id IS NULL
),
metrics(check_name,observed,expected) AS (
    SELECT 'schema.agency_table_count', count(*)::text, '4'
    FROM information_schema.tables WHERE table_schema='agency_listings' AND table_type='BASE TABLE'
    UNION ALL SELECT 'schema.franchise_table_count', count(*)::text, '4'
    FROM information_schema.tables WHERE table_schema='franchise_office' AND table_type='BASE TABLE'
    UNION ALL SELECT 'constraints.primary_keys', count(*)::text, '8' FROM keys WHERE contype='p'
    UNION ALL SELECT 'constraints.foreign_keys', count(*)::text, '5' FROM keys WHERE contype='f'
    UNION ALL SELECT 'constraints.unique_emails', count(*)::text, '2' FROM keys WHERE contype='u'
    UNION ALL SELECT 'constraints.expected_fk_matches', count(*)::text, '5'
    FROM fk JOIN expected_fk USING(child_table,child_columns,parent_table,parent_columns)
    UNION ALL SELECT 'constraints.unvalidated',count(*)::text,'0' FROM keys WHERE NOT convalidated
    UNION ALL SELECT 'constraints.disabled_fk_triggers',count(*)::text,'0'
    FROM pg_trigger t JOIN keys k ON k.oid=t.tgconstraint WHERE k.contype='f' AND t.tgenabled NOT IN ('O','A')
    UNION ALL SELECT 'constraints.fk_supporting_indexes',count(*)::text,'5'
    FROM keys k WHERE k.contype='f' AND EXISTS (
        SELECT 1 FROM pg_index i WHERE i.indrelid=k.conrelid AND i.indisvalid AND i.indisready
          AND (i.indkey::smallint[])[0]=k.conkey[1])
    UNION ALL SELECT 'constraints.unit_agent_name_foreign_keys',count(*)::text,'0'
    FROM fk WHERE child_table='franchise_office.unit' AND child_columns='agent_name'
    UNION ALL SELECT 'etl.droppable_columns_present',count(*)::text,'16'
    FROM drop_columns d JOIN information_schema.columns c
      ON c.table_schema=d.schema_name AND c.table_name=d.table_name AND c.column_name=d.column_name
    UNION ALL SELECT 'etl.property_duplicate_pairs',count(*)::text,'3'
    FROM property_pairs x JOIN agency_listings.property p USING(property_id)
    JOIN franchise_office.unit u USING(unit_id)
    WHERE p.address=x.address AND u.street_address=x.street_address
      AND p.city=u.city AND lower(p.property_type)=lower(u.property_type)
      AND p.bedrooms IS NOT DISTINCT FROM u.bedrooms AND p.area_sqm IS NOT DISTINCT FROM u.area_sqm
    UNION ALL SELECT 'etl.agent_duplicate_pairs_with_licence',count(*)::text,'2'
    FROM agent_pairs x JOIN agency_listings.agent a USING(agent_id)
    JOIN franchise_office.realtor r USING(realtor_id) JOIN franchise_office.unit u USING(unit_id)
    WHERE a.full_name=x.full_name AND btrim(r.realtor_name)=x.realtor_name AND u.agent_name=x.agent_name
      AND a.license_number IS NOT NULL AND a.license_number=r.license_id
      AND lower(regexp_replace(btrim(a.full_name),'[[:space:]]+',' ','g'))
         =lower(regexp_replace(btrim(r.realtor_name),'[[:space:]]+',' ','g'))
    UNION ALL SELECT 'etl.exact_raw_price_fixtures',count(*)::text,'5'
    FROM raw_prices x JOIN franchise_office.unit u USING(unit_id) WHERE u.asking_price=x.asking_price
    UNION ALL SELECT 'etl.exact_raw_date_boolean_fixtures',count(*)::text,'5'
    FROM raw_events x JOIN franchise_office.showing s USING(showing_id)
    WHERE s.shown_at=x.shown_at AND s.offer_made=x.offer_made
    UNION ALL SELECT 'etl.business_duplicate_4001_4002',count(*)::text,'1'
    FROM agency_listings.viewing a JOIN agency_listings.viewing b
      ON a.viewing_id=4001 AND b.viewing_id=4002
    WHERE a.listing_id=501 AND a.buyer_name='Ali Ahmed'
      AND a.viewing_date=TIMESTAMP '2026-10-30 14:00:00' AND a.duration_minutes=30
      AND (to_jsonb(a)-'viewing_id')=(to_jsonb(b)-'viewing_id')
    UNION ALL SELECT 'etl.negative_duration_3004',count(*)::text,'1'
    FROM franchise_office.showing WHERE showing_id=3004 AND duration_minutes=-15
    UNION ALL SELECT 'etl.null_area_2005',count(*)::text,'1'
    FROM franchise_office.unit WHERE unit_id=2005 AND area_sqm IS NULL
    UNION ALL SELECT 'etl.bronze_only_orphan_absent',count(*)::text,'0'
    FROM franchise_office.showing WHERE showing_id=3999 OR unit_id=9999
    UNION ALL SELECT 'descriptions.seed_rows_with_2_to_4_sentences',count(*)::text,'10'
    FROM descriptions WHERE regexp_count(description,'[.!?]([[:space:]]|$)') BETWEEN 2 AND 4
    UNION ALL SELECT 'joins.agency_viewing_listing_property_agent',count(*)::text,
        (SELECT count(*)::text FROM agency_listings.viewing)
    FROM agency_listings.viewing v JOIN agency_listings.listing l USING(listing_id)
    JOIN agency_listings.property p USING(property_id) JOIN agency_listings.agent a USING(agent_id)
    UNION ALL SELECT 'joins.franchise_showing_unit_optional_prospect',count(*)::text,
        (SELECT count(*)::text FROM franchise_office.showing)
    FROM franchise_office.showing s JOIN franchise_office.unit u USING(unit_id)
    LEFT JOIN franchise_office.prospect p USING(prospect_id)
    UNION ALL SELECT 'orphan.' || relationship,actual::text,'0' FROM orphans
),
report AS (
    SELECT 1 AS section,'rows.' || table_name AS check_name,actual::text AS observed,
           '>=' || minimum AS expected,actual>=minimum AS passed FROM row_counts
    UNION ALL SELECT 2,check_name,observed,expected,observed=expected FROM metrics
    UNION ALL SELECT 3,'columns.' || n.nspname || '.' || t.relname,
        string_agg(a.attname || ' ' || format_type(a.atttypid,a.atttypmod)
            || CASE WHEN a.attnotnull THEN ' NOT NULL' ELSE '' END, '; ' ORDER BY a.attnum),
        NULL,NULL
    FROM pg_attribute a JOIN pg_class t ON t.oid=a.attrelid
    JOIN pg_namespace n ON n.oid=t.relnamespace
    JOIN expected_tables e ON e.schema_name=n.nspname AND e.table_name=t.relname
    WHERE a.attnum>0 AND NOT a.attisdropped GROUP BY n.nspname,t.relname
    UNION ALL SELECT 4,'key.' || table_name || '.' || conname,pg_get_constraintdef(oid),NULL,NULL
    FROM keys WHERE contype IN ('p','f','u')
    UNION ALL SELECT 5,'fingerprint.agency_listings.agent',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY agent_id)),NULL,NULL FROM agency_listings.agent t
    UNION ALL SELECT 5,'fingerprint.agency_listings.property',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY property_id)),NULL,NULL FROM agency_listings.property t
    UNION ALL SELECT 5,'fingerprint.agency_listings.listing',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY listing_id)),NULL,NULL FROM agency_listings.listing t
    UNION ALL SELECT 5,'fingerprint.agency_listings.viewing',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY viewing_id)),NULL,NULL FROM agency_listings.viewing t
    UNION ALL SELECT 5,'fingerprint.franchise_office.realtor',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY realtor_id)),NULL,NULL FROM franchise_office.realtor t
    UNION ALL SELECT 5,'fingerprint.franchise_office.unit',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY unit_id)),NULL,NULL FROM franchise_office.unit t
    UNION ALL SELECT 5,'fingerprint.franchise_office.prospect',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY prospect_id)),NULL,NULL FROM franchise_office.prospect t
    UNION ALL SELECT 5,'fingerprint.franchise_office.showing',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY showing_id)),NULL,NULL FROM franchise_office.showing t
)
SELECT check_name,observed,expected,passed FROM report ORDER BY section,check_name;
