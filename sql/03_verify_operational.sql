-- IT8417 Week 2 Task 1 / Ammar (S1): read-only operational verification.
-- Run after 01, 02 and 03_seed_expand.sql, then repeat to verify idempotence.
-- Week 1 checks remain; Week 2 checks count raw fixtures and verify the published
-- matching contract as a test oracle only. No staging or canonical IDs are written.
-- Every non-NULL passed result must be true. Informational catalog rows have
-- passed=NULL and report actual implemented columns/keys for ERD comparison.
-- These checks inspect fixtures; they do not implement or mutate S2's ETL.
-- The seed holds viewings 4001 to 4030. The dashboard form adds viewings after them, so the seed
-- checks read seed_viewing, and info.viewings_added_by_form reports the rows added later.
WITH
seed_viewing AS (
    SELECT * FROM agency_listings.viewing WHERE viewing_id <= 4030
),
expected_tables(schema_name, table_name) AS (VALUES
    ('agency_listings','agent'), ('agency_listings','property'),
    ('agency_listings','listing'), ('agency_listings','viewing'),
    ('franchise_office','realtor'), ('franchise_office','unit'),
    ('franchise_office','prospect'), ('franchise_office','showing')
),
row_counts(table_name, actual, minimum) AS (
    SELECT 'agency_listings.agent', count(*), 15 FROM agency_listings.agent
    UNION ALL SELECT 'agency_listings.property', count(*), 18 FROM agency_listings.property
    UNION ALL SELECT 'agency_listings.listing', count(*), 18 FROM agency_listings.listing
    UNION ALL SELECT 'agency_listings.viewing', count(*), 30 FROM seed_viewing
    UNION ALL SELECT 'franchise_office.realtor', count(*), 15 FROM franchise_office.realtor
    UNION ALL SELECT 'franchise_office.unit', count(*), 18 FROM franchise_office.unit
    UNION ALL SELECT 'franchise_office.prospect', count(*), 15 FROM franchise_office.prospect
    UNION ALL SELECT 'franchise_office.showing', count(*), 30 FROM franchise_office.showing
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

-- Contract-based source checks only; reconciliation remains Ahmed's responsibility.
raw_properties(source_schema,source_id,raw_address) AS (
    SELECT 'agency_listings',property_id,address FROM agency_listings.property
    UNION ALL SELECT 'franchise_office',unit_id,street_address FROM franchise_office.unit
),
address_words AS (
    SELECT source_schema,source_id,word,ord
    FROM raw_properties
    CROSS JOIN LATERAL regexp_split_to_table(
        regexp_replace(lower(raw_address),'[^a-z0-9 ]',' ','g'),' +'
    ) WITH ORDINALITY AS w(word,ord)
    WHERE word<>''
),
address_keys AS (
    SELECT source_schema,source_id,string_agg(CASE word
        WHEN 'rd' THEN 'road' WHEN 'bldg' THEN 'building' WHEN 'apt' THEN 'flat'
        WHEN 'blk' THEN 'block' WHEN 'st' THEN 'street' ELSE word END,' ' ORDER BY ord) AS match_key
    FROM address_words GROUP BY source_schema,source_id
),
property_matches AS (
    SELECT a.source_id AS property_id,b.source_id AS unit_id,a.match_key
    FROM address_keys a JOIN address_keys b USING(match_key)
    WHERE a.source_schema='agency_listings' AND b.source_schema='franchise_office'
),
expected_property_matches(property_id,unit_id) AS (VALUES
    (1001,2001),(1002,2002),(1003,2003),(1006,2006),(1007,2007),(1008,2008)
),
raw_agents(source_schema,source_id,raw_name,licence) AS (
    SELECT 'agency_listings',agent_id,full_name,license_number FROM agency_listings.agent
    UNION ALL SELECT 'franchise_office',realtor_id,realtor_name,license_id FROM franchise_office.realtor
),
agent_keys AS (
    SELECT source_schema,source_id,
        btrim(regexp_replace(regexp_replace(lower(raw_name),'[^a-z0-9 ]',' ','g'),' +',' ','g')) AS match_key,
        upper(btrim(licence)) AS licence FROM raw_agents
),
agent_matches AS (
    SELECT a.source_id AS agent_id,b.source_id AS realtor_id
    FROM agent_keys a JOIN agent_keys b ON a.match_key=b.match_key
      AND a.licence IS NOT NULL AND a.licence<>'' AND a.licence=b.licence
    WHERE a.source_schema='agency_listings' AND b.source_schema='franchise_office'
),
expected_agent_matches(agent_id,realtor_id) AS (VALUES
    (101,201),(102,202),(106,206),(107,207)
),
unit_agent_resolutions AS (
    SELECT u.unit_id,count(a.source_id) AS matches
    FROM franchise_office.unit u LEFT JOIN agent_keys a
      ON a.source_schema='franchise_office'
     AND a.match_key=btrim(regexp_replace(regexp_replace(lower(u.agent_name),'[^a-z0-9 ]',' ','g'),' +',' ','g'))
    GROUP BY u.unit_id
),
business_event_groups AS (
    SELECT count(*) AS copies FROM seed_viewing
    GROUP BY listing_id,
      btrim(regexp_replace(regexp_replace(lower(buyer_name),'[^a-z0-9 ]',' ','g'),' +',' ','g')),
      viewing_date,duration_minutes,offer_made,offered_price
),
all_descriptions AS (
    SELECT description FROM agency_listings.property
    UNION ALL SELECT description FROM franchise_office.unit
),
dirty_cases(check_name,actual,minimum) AS (
    SELECT 'price.comma',count(*),3 FROM franchise_office.unit WHERE asking_price LIKE '%,%'
    UNION ALL SELECT 'price.currency',count(*),3 FROM franchise_office.unit WHERE upper(asking_price) LIKE '%BHD%'
    UNION ALL SELECT 'price.k_suffix',count(*),3 FROM franchise_office.unit WHERE upper(btrim(asking_price)) LIKE '%K'
    UNION ALL SELECT 'price.empty',count(*),3 FROM franchise_office.unit WHERE btrim(asking_price)=''
    UNION ALL SELECT 'date.iso',count(*),3 FROM franchise_office.showing WHERE shown_at ~ '^\d{4}-\d{2}-\d{2}$'
    UNION ALL SELECT 'date.day_slash',count(*),3 FROM franchise_office.showing WHERE shown_at ~ '^\d{2}/\d{2}/\d{4}$'
    UNION ALL SELECT 'date.day_dash',count(*),3 FROM franchise_office.showing WHERE shown_at ~ '^\d{2}-\d{2}-\d{4}$'
    UNION ALL SELECT 'date.day_month_name',count(*),3 FROM franchise_office.showing WHERE shown_at ~ '^\d{2} [A-Za-z]{3} \d{4}$'
    UNION ALL SELECT 'boolean.Y',count(*),3 FROM franchise_office.showing WHERE upper(btrim(offer_made))='Y'
    UNION ALL SELECT 'boolean.YES',count(*),3 FROM franchise_office.showing WHERE upper(btrim(offer_made))='YES'
    UNION ALL SELECT 'boolean.1',count(*),3 FROM franchise_office.showing WHERE btrim(offer_made)='1'
    UNION ALL SELECT 'boolean.TRUE',count(*),3 FROM franchise_office.showing WHERE upper(btrim(offer_made))='TRUE'
    UNION ALL SELECT 'boolean.N',count(*),3 FROM franchise_office.showing WHERE upper(btrim(offer_made))='N'
    UNION ALL SELECT 'boolean.NO',count(*),3 FROM franchise_office.showing WHERE upper(btrim(offer_made))='NO'
    UNION ALL SELECT 'boolean.0',count(*),3 FROM franchise_office.showing WHERE btrim(offer_made)='0'
    UNION ALL SELECT 'boolean.FALSE',count(*),3 FROM franchise_office.showing WHERE upper(btrim(offer_made))='FALSE'
    UNION ALL SELECT 'duration.negative',count(*),3 FROM franchise_office.showing WHERE duration_minutes<0
    UNION ALL SELECT 'missing.agency_phone',count(*),3 FROM agency_listings.agent WHERE phone IS NULL
    UNION ALL SELECT 'missing.franchise_mobile',count(*),3 FROM franchise_office.realtor WHERE mobile IS NULL
    UNION ALL SELECT 'missing.prospect_phone',count(*),3 FROM franchise_office.prospect WHERE phone IS NULL
    UNION ALL SELECT 'missing.agency_bedrooms',count(*),3 FROM agency_listings.property WHERE bedrooms IS NULL
    UNION ALL SELECT 'missing.franchise_bedrooms',count(*),3 FROM franchise_office.unit WHERE bedrooms IS NULL
    UNION ALL SELECT 'missing.franchise_area',count(*),3 FROM franchise_office.unit WHERE area_sqm IS NULL
    UNION ALL SELECT 'missing.agency_duration',count(*),3 FROM seed_viewing WHERE duration_minutes IS NULL
    UNION ALL SELECT 'missing.franchise_duration',count(*),3 FROM franchise_office.showing WHERE duration_minutes IS NULL
    UNION ALL SELECT 'text.lowercase_property_type',count(*),3 FROM franchise_office.unit WHERE property_type=lower(property_type)
    UNION ALL SELECT 'text.realtor_case_spacing',count(*),3 FROM franchise_office.realtor
      WHERE realtor_name IS DISTINCT FROM initcap(btrim(regexp_replace(realtor_name,' +',' ','g')))
    UNION ALL SELECT 'duplicate.property_pairs',count(*),5 FROM property_matches
    UNION ALL SELECT 'duplicate.agent_pairs_with_licence',count(*),3 FROM agent_matches
    UNION ALL SELECT 'duplicate.agency_event_groups',count(*),3 FROM business_event_groups WHERE copies>1
),
week2_metrics(check_name,observed,expected) AS (
    SELECT 'week2.source_total',sum(actual)::text,'159' FROM row_counts
    UNION ALL SELECT 'week2.property_matches.exact_manifest',count(*)::text,'6'
      FROM property_matches JOIN expected_property_matches USING(property_id,unit_id)
    UNION ALL SELECT 'week2.property_matches.unexpected',count(*)::text,'0'
      FROM property_matches p LEFT JOIN expected_property_matches e USING(property_id,unit_id) WHERE e.property_id IS NULL
    UNION ALL SELECT 'week2.property_matches.ambiguous',count(*)::text,'0' FROM (
      SELECT property_id FROM property_matches GROUP BY property_id HAVING count(*)>1
      UNION ALL SELECT unit_id FROM property_matches GROUP BY unit_id HAVING count(*)>1
    ) q
    UNION ALL SELECT 'week2.agent_matches.exact_manifest',count(*)::text,'4'
      FROM agent_matches JOIN expected_agent_matches USING(agent_id,realtor_id)
    UNION ALL SELECT 'week2.agent_matches.unexpected',count(*)::text,'0'
      FROM agent_matches a LEFT JOIN expected_agent_matches e USING(agent_id,realtor_id) WHERE e.agent_id IS NULL
    UNION ALL SELECT 'week2.agent_matches.ambiguous',count(*)::text,'0' FROM (
      SELECT agent_id FROM agent_matches GROUP BY agent_id HAVING count(*)>1
      UNION ALL SELECT realtor_id FROM agent_matches GROUP BY realtor_id HAVING count(*)>1
    ) q
    UNION ALL SELECT 'week2.control.same_name_different_licence',count(*)::text,'1'
      FROM agent_keys a JOIN agent_keys b ON a.match_key=b.match_key
      WHERE a.source_schema='agency_listings' AND a.source_id=115
        AND b.source_schema='franchise_office' AND b.source_id=215
        AND a.licence IS NOT NULL AND b.licence IS NOT NULL AND a.licence<>b.licence
    UNION ALL SELECT 'week2.control.neighbouring_villas_distinct',count(*)::text,'1'
      FROM address_keys a CROSS JOIN address_keys b WHERE a.source_id=1009 AND b.source_id=2009 AND a.match_key<>b.match_key
    UNION ALL SELECT 'week2.unit_agent_names.unresolved_or_ambiguous',count(*)::text,'0'
      FROM unit_agent_resolutions WHERE matches<>1
    UNION ALL SELECT 'week2.descriptions.all_2_to_4_sentences',count(*)::text,(SELECT count(*)::text FROM all_descriptions)
      FROM all_descriptions WHERE regexp_count(description,'[.!?]([[:space:]]|$)') BETWEEN 2 AND 4
    UNION ALL SELECT 'week2.descriptions.agency_distinct',count(DISTINCT description)::text,(SELECT count(*)::text FROM agency_listings.property)
      FROM agency_listings.property
    UNION ALL SELECT 'week2.events.duplicate_rows_to_remove',coalesce(sum(copies-1),0)::text,'3' FROM business_event_groups WHERE copies>1
    UNION ALL SELECT 'week2.events.after_agency_business_dedup',count(*)::text,'27' FROM business_event_groups
    UNION ALL SELECT 'week2.events.agency_months',count(DISTINCT date_trunc('month',viewing_date))::text,'4' FROM seed_viewing
    UNION ALL SELECT 'week2.events.franchise_months',count(DISTINCT date_trunc('month',CASE
        WHEN shown_at ~ '^\d{4}-' THEN to_date(shown_at,'YYYY-MM-DD')
        WHEN shown_at ~ '^\d{2}/' THEN to_date(shown_at,'DD/MM/YYYY')
        WHEN shown_at ~ '^\d{2}-' THEN to_date(shown_at,'DD-MM-YYYY')
        ELSE to_date(shown_at,'DD Mon YYYY') END))::text,'4'
      FROM franchise_office.showing
    UNION ALL SELECT 'week2.events.before_listing_date',count(*)::text,'0'
      FROM agency_listings.viewing v JOIN agency_listings.listing l USING(listing_id) WHERE v.viewing_date::date<l.listed_at
    UNION ALL SELECT 'week2.events.future_completed_agency',count(*)::text,'0'
      FROM seed_viewing WHERE viewing_status='Completed' AND viewing_date::date>DATE '2026-11-17'
    UNION ALL SELECT 'week2.original_rows.agency_listings.agent',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY agent_id)),'18908ddca78a9151356d5fffdf7dbb0e' FROM agency_listings.agent t WHERE agent_id BETWEEN 101 AND 105
    UNION ALL SELECT 'week2.original_rows.agency_listings.property',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY property_id)),'36d57745a1f41925fcb308068277a588' FROM agency_listings.property t WHERE property_id BETWEEN 1001 AND 1005
    UNION ALL SELECT 'week2.original_rows.agency_listings.listing',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY listing_id)),'5080343ac3ef27e4e53321caeb9dcc1d' FROM agency_listings.listing t WHERE listing_id BETWEEN 501 AND 505
    UNION ALL SELECT 'week2.original_rows.agency_listings.viewing',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY viewing_id)),'15ea4c08f28d3fa04a4758ec6a3549a8' FROM agency_listings.viewing t WHERE viewing_id BETWEEN 4001 AND 4006
    UNION ALL SELECT 'week2.original_rows.franchise_office.realtor',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY realtor_id)),'931667bf4821bdda22a9435717d5488b' FROM franchise_office.realtor t WHERE realtor_id BETWEEN 201 AND 205
    UNION ALL SELECT 'week2.original_rows.franchise_office.unit',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY unit_id)),'7893c940f9f0934f9a6abc8dc8314c9f' FROM franchise_office.unit t WHERE unit_id BETWEEN 2001 AND 2005
    UNION ALL SELECT 'week2.original_rows.franchise_office.prospect',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY prospect_id)),'796a209c05b45be33f0189c447441652' FROM franchise_office.prospect t WHERE prospect_id BETWEEN 601 AND 605
    UNION ALL SELECT 'week2.original_rows.franchise_office.showing',md5(string_agg(to_jsonb(t)::text,'|' ORDER BY showing_id)),'e6b3f6dbcdf056f81773941d7649b291' FROM franchise_office.showing t WHERE showing_id BETWEEN 3001 AND 3005
),
metrics(check_name,observed,expected) AS (
    -- Week 3: the Flow 4 target property_interest_summary is the fifth agency table; a named
    -- set still fails on a missing or an extra base table.
    SELECT 'schema.agency_base_tables', coalesce(string_agg(table_name::text, ',' ORDER BY table_name),''),
           'agent,listing,property,property_interest_summary,viewing'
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
    UNION ALL SELECT 'etl.week1_property_duplicate_pairs',count(*)::text,'3'
    FROM property_pairs x JOIN agency_listings.property p USING(property_id)
    JOIN franchise_office.unit u USING(unit_id)
    WHERE p.address=x.address AND u.street_address=x.street_address
      AND p.city=u.city AND lower(p.property_type)=lower(u.property_type)
      AND p.bedrooms IS NOT DISTINCT FROM u.bedrooms AND p.area_sqm IS NOT DISTINCT FROM u.area_sqm
    UNION ALL SELECT 'etl.week1_agent_duplicate_pairs_with_licence',count(*)::text,'2'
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
    UNION ALL SELECT 'descriptions.week1_rows_with_2_to_4_sentences',count(*)::text,'10'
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
    UNION ALL SELECT 1,'info.viewings_added_by_form',count(*)::text,NULL,NULL FROM agency_listings.viewing WHERE viewing_id > 4030
    UNION ALL SELECT 2,check_name,observed,expected,observed=expected FROM metrics
    UNION ALL SELECT 2,check_name,observed,expected,observed=expected FROM week2_metrics
    UNION ALL SELECT 2,'dirty.'||check_name,actual::text,'>='||minimum,actual>=minimum FROM dirty_cases
    UNION ALL SELECT 2,'week2.rows_in_range.'||table_name,actual::text,'15..30',actual BETWEEN 15 AND 30 FROM row_counts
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

-- Week 3: per-table row counts (8 source tables, then the Flow 4 target), read-only.
SELECT schema_name,table_name,rows FROM (
    SELECT 1 AS ord,'agency_listings' AS schema_name,'agent' AS table_name,count(*) AS rows FROM agency_listings.agent
    UNION ALL SELECT 2,'agency_listings','property',count(*) FROM agency_listings.property
    UNION ALL SELECT 3,'agency_listings','listing',count(*) FROM agency_listings.listing
    UNION ALL SELECT 4,'agency_listings','viewing',count(*) FROM agency_listings.viewing
    UNION ALL SELECT 5,'franchise_office','realtor',count(*) FROM franchise_office.realtor
    UNION ALL SELECT 6,'franchise_office','unit',count(*) FROM franchise_office.unit
    UNION ALL SELECT 7,'franchise_office','prospect',count(*) FROM franchise_office.prospect
    UNION ALL SELECT 8,'franchise_office','showing',count(*) FROM franchise_office.showing
    UNION ALL SELECT 9,'agency_listings','property_interest_summary',count(*) FROM agency_listings.property_interest_summary
) c ORDER BY ord;
