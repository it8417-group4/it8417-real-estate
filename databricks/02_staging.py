# Databricks notebook source
# MAGIC %md
# MAGIC # 02 · Staging: bronze → typed, cleansed, de-duplicated, reconciled
# MAGIC Owner: Ahmed (S2) · Week 2, Tasks 3 and 4 · Rules and names: `docs/staging_contract.md`
# MAGIC
# MAGIC Reads the 8 `real_estate.bronze.*` tables and rebuilds these `real_estate.staging` tables:
# MAGIC `excluded_columns`, `map_property`, `map_agent`, `stg_property`, `stg_agent`, `stg_viewing`.
# MAGIC
# MAGIC - **Full reload:** every table is `CREATE OR REPLACE TABLE`, so the same bronze gives the same result.
# MAGIC - **Unattended:** no widgets, no input, no display-only cells. It is the `staging` task of the job
# MAGIC   (bronze → staging → gold).
# MAGIC - **Never fails on bad data:** values that cannot be parsed become NULL and are counted.
# MAGIC - **Steps** (contract section 10): read bronze → typing → cleansing → dedup → reconciliation.
# MAGIC   Steps in between are temporary views; only the contract tables are written.
# MAGIC - Row counts per step (`step_log`) and data quality counts (`dq_counts`) are collected in memory
# MAGIC   and written at the end to `staging.etl_step_log` and `staging.dq_checks` (both keep history).
# MAGIC - **Bronze tests** (on the raw bronze tables): identical primary keys and orphans. Every check writes
# MAGIC   a row, also when it finds 0.

# COMMAND ----------

# Setup: names, time zone, run ID and the in-memory counters.
import uuid

from pyspark.sql import functions as F

CATALOG = "real_estate"
BRONZE = f"{CATALOG}.bronze"
STAGING = f"{CATALOG}.staging"

# Bronze stores the source's Bahrain clock times as UTC values (the JDBC read runs in UTC).
# Pin UTC so a 14:00 viewing stays 14:00 and its date never shifts by a day.
spark.conf.set("spark.sql.session.timeZone", "UTC")

step_log = []   # (step, table_name, rows_in, rows_out, note)  -> staging.etl_step_log in Task 4
dq_counts = []  # (check_name, table_name, failed_rows)        -> staging.dq_checks in Task 4
rows = {}       # latest row count per table or view, reused as rows_in of the next step


def run_sql(*statements):
    """Run SQL statements in order (spark.sql takes one statement at a time)."""
    for statement in statements:
        spark.sql(statement)


def counts(*names):
    """Row counts of several tables or views in one query (one small Spark job, not one per table)."""
    query = " UNION ALL ".join(f"SELECT '{n}' AS name, count(*) AS n FROM {n}" for n in names)
    result = {r["name"]: r["n"] for r in spark.sql(query).collect()}
    rows.update(result)
    return result


def scalar(query):
    """First value of the first row of a query."""
    return spark.sql(query).collect()[0][0]


def log_step(step, table_name, rows_in, rows_out, note=None):
    step_log.append((step, table_name, int(rows_in), int(rows_out), note))


# The two log tables (contract section 10). The bronze notebook creates etl_step_log with the same definition.
run_sql(
    f"""CREATE TABLE IF NOT EXISTS {STAGING}.etl_step_log (
        run_id STRING NOT NULL, run_ts TIMESTAMP NOT NULL, step STRING NOT NULL, table_name STRING NOT NULL,
        rows_in BIGINT NOT NULL, rows_out BIGINT NOT NULL, note STRING)""",
    f"""CREATE TABLE IF NOT EXISTS {STAGING}.dq_checks (
        check_name STRING NOT NULL, table_name STRING NOT NULL, failed_rows BIGINT NOT NULL,
        run_ts TIMESTAMP NOT NULL)""",
)
run_ts = scalar("SELECT current_timestamp()")   # start of this run: every log row of the run gets it


def job_run_id():
    """The job's run ID when the job runs this notebook (task parameter run_id = {{job.run_id}}), else None.
    Reading a parameter that was not passed raises an error; it never creates a widget."""
    try:
        return dbutils.widgets.get("run_id") or None
    except Exception:
        return None


# run_id: the job run ID, so bronze and staging of one job run share it. Run by hand there is no job:
# staging then joins the bronze load it is about to read (the latest bronze_load run), and only makes a
# new ID if bronze never logged a run.
latest_bronze = spark.sql(f"SELECT run_id FROM {STAGING}.etl_step_log WHERE step = 'bronze_load' "
                          "ORDER BY run_ts DESC LIMIT 1").collect()
run_id = job_run_id() or (latest_bronze[0][0] if latest_bronze else f"manual-{uuid.uuid4()}")
print(f"run_id {run_id}")

# COMMAND ----------

# The rules of the contract (sections 3 and 8), defined once as SQL functions so every table uses
# exactly the same rule. They are temporary: they exist only while this notebook runs.
run_sql(
    # Text noise: trim and collapse repeated spaces; blank text becomes NULL.
    """CREATE OR REPLACE TEMPORARY FUNCTION clean_text(x STRING) RETURNS STRING
       RETURN nullif(trim(regexp_replace(x, ' +', ' ')), '')""",
    # 3.2 name key: lower-case, punctuation removed, spaces collapsed (' SARA  ALI ' -> 'sara ali').
    """CREATE OR REPLACE TEMPORARY FUNCTION norm_name(x STRING) RETURNS STRING
       RETURN nullif(trim(regexp_replace(regexp_replace(lower(x), '[^a-z0-9 ]', ''), ' +', ' ')), '')""",
    # 3.2 licence key: trim and upper-case.
    """CREATE OR REPLACE TEMPORARY FUNCTION norm_licence(x STRING) RETURNS STRING
       RETURN nullif(upper(trim(x)), '')""",
    # 3.1 address key: lower-case, punctuation -> space, word synonyms, spaces collapsed
    # ('Flat 4, Bldg 88, Juffair' and 'apt 4 building 88 juffair' -> 'flat 4 building 88 juffair').
    """CREATE OR REPLACE TEMPORARY FUNCTION norm_address(x STRING) RETURNS STRING
       RETURN nullif(array_join(transform(
                split(trim(regexp_replace(regexp_replace(lower(x), '[^a-z0-9 ]', ' '), ' +', ' ')), ' '),
                w -> CASE w WHEN 'rd' THEN 'road' WHEN 'bldg' THEN 'building' WHEN 'apt' THEN 'flat'
                            WHEN 'blk' THEN 'block' WHEN 'st' THEN 'street' ELSE w END), ' '), '')""",
    # 8 price, part 1: upper-case, remove BHD/BD and every symbol except digits . - K ('BHD 85,000' -> '85000').
    """CREATE OR REPLACE TEMPORARY FUNCTION price_text(x STRING) RETURNS STRING
       RETURN regexp_replace(regexp_replace(upper(trim(x)), 'BHD|BD', ''), '[^0-9.K-]', '')""",
    # 8 price, part 2: a trailing K means x 1000 ('210K' -> 210000); unparseable -> NULL, never an error.
    """CREATE OR REPLACE TEMPORARY FUNCTION price_value(x STRING) RETURNS DECIMAL(14,2)
       RETURN CASE WHEN price_text(x) LIKE '%K'
                   THEN try_cast(left(price_text(x), length(price_text(x)) - 1) AS DECIMAL(14,2)) * 1000
                   ELSE try_cast(price_text(x) AS DECIMAL(14,2)) END""",
    # 8 price, part 3: empty, unparseable or <= 0 -> NULL.
    """CREATE OR REPLACE TEMPORARY FUNCTION parse_price(x STRING) RETURNS DECIMAL(12,2)
       RETURN CASE WHEN price_value(x) > 0 THEN try_cast(price_value(x) AS DECIMAL(12,2)) END""",
    # 8 dates: ISO first, then day-first formats only (Bahrain dates are never month-first).
    """CREATE OR REPLACE TEMPORARY FUNCTION parse_date(x STRING) RETURNS DATE
       RETURN coalesce(try_to_date(trim(x), 'yyyy-MM-dd'), try_to_date(trim(x), 'd/M/yyyy'),
                       try_to_date(trim(x), 'd-M-yyyy'), try_to_date(trim(x), 'd MMM yyyy'))""",
    # 8 booleans: Y/YES/TRUE/T/1 -> TRUE, N/NO/FALSE/F/0 -> FALSE, anything else -> NULL.
    """CREATE OR REPLACE TEMPORARY FUNCTION parse_bool(x STRING) RETURNS BOOLEAN
       RETURN CASE WHEN upper(trim(x)) IN ('Y', 'YES', 'TRUE', 'T', '1') THEN TRUE
                   WHEN upper(trim(x)) IN ('N', 'NO', 'FALSE', 'F', '0') THEN FALSE END""",
    # 8 durations: <= 0 is impossible -> NULL (the row is kept).
    """CREATE OR REPLACE TEMPORARY FUNCTION valid_duration(x INT) RETURNS INT
       RETURN CASE WHEN x > 0 THEN x END""",
)

# COMMAND ----------

# Read bronze. Two things happen before anything else:
# 1. One row per source primary key. PostgreSQL cannot produce identical-PK rows, but a bronze test row
#    or a double load could; dropping them first means nothing downstream is counted twice. The row kept
#    is chosen by a fixed order (its full contents), so every run keeps the same one.
# 2. Column exclusion: the 2 droppable columns per table (contract section 9) and the 2 bronze lineage
#    columns are not carried into staging.
TABLES = {  # source table -> primary key
    "agency_listings.agent": "agent_id",
    "agency_listings.property": "property_id",
    "agency_listings.listing": "listing_id",
    "agency_listings.viewing": "viewing_id",
    "franchise_office.realtor": "realtor_id",
    "franchise_office.unit": "unit_id",
    "franchise_office.prospect": "prospect_id",
    "franchise_office.showing": "showing_id",
}
EXCLUDED = [  # (source_table, column_name, reason): the same 16 rows as contract section 9
    ("agency_listings.agent", "internal_notes", "Free-text staff notes; no analytical use and may hold personal remarks (data minimisation)."),
    ("agency_listings.agent", "desk_extension", "Internal phone extension; not an attribute of the agent dimension."),
    ("agency_listings.property", "maintenance_notes", "Internal maintenance text; not used by any measure or dimension."),
    ("agency_listings.property", "internal_reference", "Internal tracking code; property_id already identifies the property."),
    ("agency_listings.listing", "commission_rate", "Confidential commercial term; not needed for viewing analytics."),
    ("agency_listings.listing", "marketing_notes", "Free-text marketing instructions; cannot be analysed."),
    ("agency_listings.viewing", "staff_comment", "Free-text staff comment; not a measure and may hold personal remarks."),
    ("agency_listings.viewing", "internal_followup_code", "Internal workflow code; no analytical meaning."),
    ("franchise_office.realtor", "private_memo", "Private staff notes; data minimisation."),
    ("franchise_office.realtor", "desk_location", "Office seating detail; not needed for analysis."),
    ("franchise_office.unit", "mls_internal_code", "Internal listing code; unit_id already identifies the unit."),
    ("franchise_office.unit", "owner_private_notes", "Confidential owner notes; data minimisation."),
    ("franchise_office.prospect", "staff_private_memo", "Private staff notes about a buyer; personal data not needed."),
    ("franchise_office.prospect", "desk_callback_note", "Internal callback instruction; operational only."),
    ("franchise_office.showing", "internal_route_code", "Internal scheduling code; no analytical meaning."),
    ("franchise_office.showing", "staff_private_notes", "Private staff comments; not a measure."),
]
LINEAGE = ["_source", "_ingested_at"]


def bronze_name(src):
    return f"{BRONZE}.{src.replace('.', '__')}"   # agency_listings.agent -> bronze.agency_listings__agent


def src_view(src):
    return "src_" + src.split(".")[1]             # agency_listings.agent -> src_agent


for src, pk in TABLES.items():
    columns = spark.table(bronze_name(src)).columns
    drop = [c for table, c, _ in EXCLUDED if table == src]
    missing = [c for c in [pk] + drop + LINEAGE if c not in columns]
    # A missing column means the frozen source schema changed: stop instead of guessing.
    assert not missing, f"{bronze_name(src)} has no column(s) {missing}: source schema changed"
    keep = ", ".join(c for c in columns if c not in drop + LINEAGE)
    spark.sql(f"""
        CREATE OR REPLACE TEMP VIEW {src_view(src)} AS
        SELECT {keep}
        FROM (SELECT *, row_number() OVER (PARTITION BY {pk} ORDER BY to_json(struct(*))) AS pk_rank
              FROM {bronze_name(src)})
        WHERE pk_rank = 1
    """)

# The list of excluded columns with the reason, as a table for the report and the Data Quality page.
excluded_values = ", ".join(f"('{t}', '{c}', '{r}')" for t, c, r in EXCLUDED)
spark.sql(f"""
    CREATE OR REPLACE TABLE {STAGING}.excluded_columns AS
    SELECT * FROM VALUES {excluded_values} AS t(source_table, column_name, reason)
""")

# Bronze test 1, duplicate_pk: rows beyond the first per primary-key value = bronze rows - rows kept above.
counts(*[bronze_name(t) for t in TABLES], *[src_view(t) for t in TABLES])
for t in TABLES:
    dq_counts.append(("duplicate_pk", "bronze." + t.replace(".", "__"), rows[bronze_name(t)] - rows[src_view(t)]))

# COMMAND ----------

# Bronze test 2, orphans: a child row whose parent ID is not in the parent bronze table (contract section 10).
# A NULL ID is not an orphan (it points at nothing), the same rule as a foreign key; only showing.prospect_id
# may be NULL. Viewings reach their property and agent through the listing, so the listing tests cover them.
# The franchise agent is plain text (unit.agent_name, no ID), so it cannot be an orphan; staging resolves it
# and counts what it cannot resolve as unresolved_viewing.
ORPHAN_CHECKS = {  # check_name -> (child table, parent table, ID column, the same name in both)
    "orphan_viewing_listing": ("agency_listings.viewing", "agency_listings.listing", "listing_id"),
    "orphan_listing_property": ("agency_listings.listing", "agency_listings.property", "property_id"),
    "orphan_listing_agent": ("agency_listings.listing", "agency_listings.agent", "agent_id"),
    "orphan_showing_unit": ("franchise_office.showing", "franchise_office.unit", "unit_id"),
    "orphan_showing_prospect": ("franchise_office.showing", "franchise_office.prospect", "prospect_id"),
}
orphans = {r["check_name"]: r["n"] for r in spark.sql(" UNION ALL ".join(
    f"""SELECT '{check}' AS check_name, count(*) AS n
        FROM {bronze_name(child)} c LEFT ANTI JOIN {bronze_name(parent)} p ON p.{key} = c.{key}
        WHERE c.{key} IS NOT NULL"""
    for check, (child, parent, key) in ORPHAN_CHECKS.items())).collect()}
for check, (child, _, _) in ORPHAN_CHECKS.items():
    dq_counts.append((check, "bronze." + child.replace(".", "__"), orphans[check]))

# COMMAND ----------

# Step "typing": the 3 franchise columns stored as TEXT get real types. The other columns already have
# their PostgreSQL types in bronze (BIGINT, INT, DECIMAL, DATE, TIMESTAMP, BOOLEAN).
# The raw text is kept next to the typed value, so a missing value can be told apart from an unparseable one.
run_sql(
    """CREATE OR REPLACE TEMP VIEW typed_unit AS
       SELECT * EXCEPT (asking_price),
              asking_price AS asking_price_raw,
              parse_price(asking_price) AS asking_price          -- TEXT -> DECIMAL(12,2)
       FROM src_unit""",
    """CREATE OR REPLACE TEMP VIEW typed_showing AS
       SELECT * EXCEPT (shown_at, offer_made),
              shown_at AS shown_at_raw,
              parse_date(shown_at) AS shown_date,                 -- TEXT -> DATE
              offer_made AS offer_made_raw,
              parse_bool(offer_made) AS offer_made                -- TEXT -> BOOLEAN
       FROM src_showing""",
)

TYPED = {t: src_view(t) for t in TABLES}   # tables without TEXT columns pass through unchanged
TYPED["franchise_office.unit"] = "typed_unit"
TYPED["franchise_office.showing"] = "typed_showing"
counts("typed_unit", "typed_showing")
for t, view in TYPED.items():
    dropped = rows[bronze_name(t)] - rows[view]
    log_step("typing", t, rows[bronze_name(t)], rows[view],
             f"{dropped} identical-PK rows dropped" if dropped else None)

# COMMAND ----------

# Step "cleansing", properties: trimmed text, initcap types, and the address match key (section 3.1).
run_sql(
    """CREATE OR REPLACE TEMP VIEW clean_property AS
       SELECT property_id,
              trim(address) AS address,
              norm_address(address) AS address_key,
              clean_text(city) AS city,
              initcap(clean_text(property_type)) AS property_type,   -- 'villa' -> 'Villa'
              bedrooms, area_sqm, construction_year                  -- NULL kept, never guessed
       FROM src_property""",
    """CREATE OR REPLACE TEMP VIEW clean_unit AS
       SELECT unit_id,
              trim(street_address) AS address,
              norm_address(street_address) AS address_key,
              clean_text(city) AS city,
              initcap(clean_text(property_type)) AS property_type,
              bedrooms, area_sqm,
              asking_price, asking_price_raw,
              initcap(clean_text(agent_name)) AS agent_name,
              norm_name(agent_name) AS agent_name_key                -- lookup key into map_agent (3.3)
       FROM typed_unit""",
)
counts("clean_property", "clean_unit")
log_step("cleansing", "agency_listings.property", rows["src_property"], rows["clean_property"])
log_step("cleansing", "franchise_office.unit", rows["typed_unit"], rows["clean_unit"])

# COMMAND ----------

# Step "cleansing", agents: both offices get the same column names, plus the name and licence keys (3.2).
# Office: hyphen -> space before initcap, so agency 'AMWAJ-ISLANDS' reads like franchise 'Amwaj Islands'.
run_sql(
    """CREATE OR REPLACE TEMP VIEW clean_agent AS
       SELECT agent_id,
              initcap(clean_text(full_name)) AS agent_name,
              norm_name(full_name) AS name_key,
              lower(clean_text(email)) AS email,
              clean_text(phone) AS phone,
              initcap(clean_text(replace(office_code, '-', ' '))) AS office_name,
              norm_licence(license_number) AS license_number
       FROM src_agent""",
    """CREATE OR REPLACE TEMP VIEW clean_realtor AS
       SELECT realtor_id,
              initcap(clean_text(realtor_name)) AS agent_name,       -- ' SARA  ALI ' -> 'Sara Ali'
              norm_name(realtor_name) AS name_key,
              lower(clean_text(work_email)) AS email,
              clean_text(mobile) AS phone,
              initcap(clean_text(replace(branch_name, '-', ' '))) AS office_name,
              norm_licence(license_id) AS license_number
       FROM src_realtor""",
)
counts("clean_agent", "clean_realtor")
log_step("cleansing", "agency_listings.agent", rows["src_agent"], rows["clean_agent"])
log_step("cleansing", "franchise_office.realtor", rows["src_realtor"], rows["clean_realtor"])

# COMMAND ----------

# Step "cleansing", events: durations <= 0 -> NULL (row kept), trimmed names and statuses.
# buyer_key is the normalised buyer name used by the business-duplicate rule (3.4).
run_sql(
    """CREATE OR REPLACE TEMP VIEW clean_listing AS
       SELECT listing_id, property_id, agent_id, asking_price, listed_at,
              initcap(clean_text(status)) AS status
       FROM src_listing""",
    """CREATE OR REPLACE TEMP VIEW clean_viewing AS
       SELECT viewing_id, listing_id,
              clean_text(buyer_name) AS buyer_name,
              norm_name(buyer_name) AS buyer_key,
              viewing_date AS viewing_ts,
              duration_minutes AS duration_raw,
              valid_duration(duration_minutes) AS duration_minutes,
              offer_made, offered_price,
              initcap(clean_text(viewing_status)) AS viewing_status
       FROM src_viewing""",
    """CREATE OR REPLACE TEMP VIEW clean_showing AS
       SELECT showing_id, unit_id, prospect_id,
              shown_date, shown_at_raw,
              duration_minutes AS duration_raw,
              valid_duration(duration_minutes) AS duration_minutes,   -- -15 -> NULL
              offer_made, offer_made_raw, price_at_viewing,
              initcap(clean_text(showing_status)) AS showing_status
       FROM typed_showing""",
    """CREATE OR REPLACE TEMP VIEW clean_prospect AS
       SELECT prospect_id, clean_text(prospect_name) AS prospect_name
       FROM src_prospect""",
)
counts("clean_listing", "clean_viewing", "clean_showing", "clean_prospect")
log_step("cleansing", "agency_listings.listing", rows["src_listing"], rows["clean_listing"])
log_step("cleansing", "agency_listings.viewing", rows["src_viewing"], rows["clean_viewing"])
log_step("cleansing", "franchise_office.showing", rows["typed_showing"], rows["clean_showing"])
log_step("cleansing", "franchise_office.prospect", rows["src_prospect"], rows["clean_prospect"])

# COMMAND ----------

# Step "dedup", properties -> staging.map_property (section 3.1, D1).
# A unit with the same address key as an agency property is the same property: the agency ID survives.
# If a unit matches several agency properties, the lowest property_id wins. Every source ID gets a row.
spark.sql(f"""
    CREATE OR REPLACE TABLE {STAGING}.map_property AS
    WITH unit_match AS (
        SELECT u.unit_id, min(p.property_id) AS property_id
        FROM clean_unit u
        JOIN clean_property p ON p.address_key = u.address_key
        GROUP BY u.unit_id
    ),
    all_ids AS (
        SELECT 'agency_listings' AS source_schema, property_id AS source_id,
               property_id AS canonical_property_id, address_key AS match_key
        FROM clean_property
        UNION ALL
        SELECT 'franchise_office', u.unit_id, coalesce(m.property_id, u.unit_id), u.address_key
        FROM clean_unit u
        LEFT JOIN unit_match m ON m.unit_id = u.unit_id
    )
    SELECT CAST(source_schema AS STRING) AS source_schema,
           CAST(source_id AS BIGINT) AS source_id,
           CAST(canonical_property_id AS BIGINT) AS canonical_property_id,
           CAST(coalesce(match_key, '') AS STRING) AS match_key
    FROM all_ids
""")
rows["canonical_properties"] = scalar(
    f"SELECT count(DISTINCT canonical_property_id) FROM {STAGING}.map_property")
merged = rows["clean_property"] + rows["clean_unit"] - rows["canonical_properties"]
log_step("dedup", "staging.stg_property", rows["clean_property"] + rows["clean_unit"],
         rows["canonical_properties"], f"{merged} cross-schema duplicates merged")

# COMMAND ----------

# Step "dedup", agents -> staging.map_agent (sections 3.2, 3.3, D1, D5).
# A realtor is the same person as an agent when the name keys are equal AND the licences are equal
# (the name alone decides only if one licence is missing). The agency ID survives.
# A unit.agent_name that matches no realtor and no agent becomes a name-only agent: 900000 + rank.
spark.sql(f"""
    CREATE OR REPLACE TABLE {STAGING}.map_agent AS
    WITH realtor_match AS (
        SELECT r.realtor_id, min(a.agent_id) AS agent_id
        FROM clean_realtor r
        JOIN clean_agent a
          ON a.name_key = r.name_key
         AND (a.license_number = r.license_number OR a.license_number IS NULL OR r.license_number IS NULL)
        GROUP BY r.realtor_id
    ),
    known AS (
        SELECT 'agency_listings' AS source_schema, agent_id AS source_id,
               agent_id AS canonical_agent_id, name_key AS match_key
        FROM clean_agent
        UNION ALL
        SELECT 'franchise_office', r.realtor_id, coalesce(m.agent_id, r.realtor_id), r.name_key
        FROM clean_realtor r
        LEFT JOIN realtor_match m ON m.realtor_id = r.realtor_id
    ),
    name_only AS (
        SELECT DISTINCT u.agent_name_key AS match_key
        FROM clean_unit u
        LEFT ANTI JOIN known k ON k.match_key = u.agent_name_key
        WHERE u.agent_name_key IS NOT NULL
    ),
    all_ids AS (
        SELECT * FROM known
        UNION ALL
        SELECT 'franchise_office.unit_agent_name',
               900000 + dense_rank() OVER (ORDER BY match_key),
               900000 + dense_rank() OVER (ORDER BY match_key),
               match_key
        FROM name_only
    )
    SELECT CAST(source_schema AS STRING) AS source_schema,
           CAST(source_id AS BIGINT) AS source_id,
           CAST(canonical_agent_id AS BIGINT) AS canonical_agent_id,
           CAST(coalesce(match_key, '') AS STRING) AS match_key
    FROM all_ids
""")

# The agent of each franchise unit (3.3): look the name up as a realtor first, then as an agency agent,
# then as a name-only agent. If one name belongs to several IDs, the lowest source ID wins.
spark.sql(f"""
    CREATE OR REPLACE TEMP VIEW unit_agent AS
    WITH by_name AS (
        SELECT source_schema, match_key, min(source_id) AS source_id,
               min_by(canonical_agent_id, source_id) AS canonical_agent_id
        FROM {STAGING}.map_agent
        GROUP BY source_schema, match_key
    )
    SELECT u.unit_id,
           coalesce(r.source_id, a.source_id, n.source_id) AS source_agent_id,
           coalesce(r.canonical_agent_id, a.canonical_agent_id, n.canonical_agent_id) AS canonical_agent_id
    FROM clean_unit u
    LEFT JOIN by_name r ON r.source_schema = 'franchise_office' AND r.match_key = u.agent_name_key
    LEFT JOIN by_name a ON a.source_schema = 'agency_listings' AND a.match_key = u.agent_name_key
    LEFT JOIN by_name n ON n.source_schema = 'franchise_office.unit_agent_name' AND n.match_key = u.agent_name_key
""")
name_only = scalar(f"SELECT count(*) FROM {STAGING}.map_agent "
                   "WHERE source_schema = 'franchise_office.unit_agent_name'")
rows["canonical_agents"] = scalar(f"SELECT count(DISTINCT canonical_agent_id) FROM {STAGING}.map_agent")
merged = rows["clean_agent"] + rows["clean_realtor"] + name_only - rows["canonical_agents"]
log_step("dedup", "staging.stg_agent", rows["clean_agent"] + rows["clean_realtor"] + name_only,
         rows["canonical_agents"], f"{merged} cross-schema duplicates merged, {name_only} name-only agents")

# COMMAND ----------

# Step "dedup", events (section 3.4, D6): two agency viewings with the same listing, buyer, time and
# measures are one event typed in twice; the lowest viewing_id is kept. PARTITION BY treats NULLs as
# equal, like the null-safe <=> of the contract. Franchise showings have a date only, so none are removed.
spark.sql("""
    CREATE OR REPLACE TEMP VIEW dedup_viewing AS
    SELECT *
    FROM clean_viewing
    QUALIFY row_number() OVER (
        PARTITION BY listing_id, buyer_key, viewing_ts, duration_minutes, offer_made, offered_price
        ORDER BY viewing_id) = 1
""")
counts("dedup_viewing")
removed = rows["clean_viewing"] - rows["dedup_viewing"]
# Not a dq check: removing them is the designed result of this step, shown here in the step log (60 -> 57).
log_step("dedup", "staging.stg_viewing", rows["clean_viewing"] + rows["clean_showing"],
         rows["dedup_viewing"] + rows["clean_showing"], f"{removed} business-duplicate viewings removed")

# COMMAND ----------

# Step "reconciliation" -> staging.stg_property (section 4): one row per canonical property.
# A merged property takes the agency values first and fills a NULL from its franchise unit.
# Agency price = the current listing: Active first, then latest listed_at, then highest listing_id.
spark.sql(f"""
    CREATE OR REPLACE TABLE {STAGING}.stg_property AS
    WITH current_listing AS (
        SELECT property_id, asking_price
        FROM clean_listing
        QUALIFY row_number() OVER (
            PARTITION BY property_id
            ORDER BY CASE WHEN status = 'Active' THEN 0 ELSE 1 END, listed_at DESC NULLS LAST, listing_id DESC) = 1
    ),
    merged_unit AS (
        SELECT m.canonical_property_id, u.*
        FROM {STAGING}.map_property m
        JOIN clean_unit u ON m.source_schema = 'franchise_office' AND m.source_id = u.unit_id
        WHERE m.canonical_property_id <> u.unit_id
        QUALIFY row_number() OVER (PARTITION BY m.canonical_property_id ORDER BY u.unit_id) = 1
    ),
    all_properties AS (
        SELECT p.property_id AS canonical_property_id, 'agency' AS source_office,
               mu.unit_id IS NOT NULL AS in_both_offices,
               p.address,
               coalesce(p.city, mu.city) AS city,
               coalesce(p.property_type, mu.property_type) AS property_type,
               coalesce(p.bedrooms, mu.bedrooms) AS bedrooms,
               coalesce(p.area_sqm, mu.area_sqm) AS area_sqm,
               coalesce(cl.asking_price, mu.asking_price) AS asking_price,
               p.construction_year
        FROM clean_property p
        LEFT JOIN merged_unit mu ON mu.canonical_property_id = p.property_id
        LEFT JOIN current_listing cl ON cl.property_id = p.property_id
        UNION ALL
        SELECT u.unit_id, 'franchise', FALSE, u.address, u.city, u.property_type,
               u.bedrooms, u.area_sqm, u.asking_price, NULL
        FROM clean_unit u
        JOIN {STAGING}.map_property m ON m.source_schema = 'franchise_office' AND m.source_id = u.unit_id
        WHERE m.canonical_property_id = u.unit_id
    )
    SELECT CAST(canonical_property_id AS BIGINT) AS canonical_property_id,
           CAST(source_office AS STRING) AS source_office,
           CAST(in_both_offices AS BOOLEAN) AS in_both_offices,
           CAST(address AS STRING) AS address,
           CAST(city AS STRING) AS city,
           CAST(property_type AS STRING) AS property_type,
           CAST(bedrooms AS INT) AS bedrooms,
           CAST(area_sqm AS DECIMAL(10,2)) AS area_sqm,
           CAST(asking_price AS DECIMAL(12,2)) AS asking_price,
           CAST(construction_year AS INT) AS construction_year
    FROM all_properties
""")
counts(f"{STAGING}.stg_property")
log_step("reconciliation", "staging.stg_property", rows["canonical_properties"], rows[f"{STAGING}.stg_property"])

# COMMAND ----------

# Step "reconciliation" -> staging.stg_agent (section 5): one row per canonical agent.
# A merged agent takes the agency values first and fills a NULL from the realtor.
spark.sql(f"""
    CREATE OR REPLACE TABLE {STAGING}.stg_agent AS
    WITH merged_realtor AS (
        SELECT m.canonical_agent_id, r.*
        FROM {STAGING}.map_agent m
        JOIN clean_realtor r ON m.source_schema = 'franchise_office' AND m.source_id = r.realtor_id
        WHERE m.canonical_agent_id <> r.realtor_id
        QUALIFY row_number() OVER (PARTITION BY m.canonical_agent_id ORDER BY r.realtor_id) = 1
    ),
    name_only AS (
        SELECT m.canonical_agent_id, min(u.agent_name) AS agent_name
        FROM {STAGING}.map_agent m
        JOIN clean_unit u ON u.agent_name_key = m.match_key
        WHERE m.source_schema = 'franchise_office.unit_agent_name'
        GROUP BY m.canonical_agent_id
    ),
    all_agents AS (
        SELECT a.agent_id AS canonical_agent_id, 'agency' AS source_office, FALSE AS name_only,
               mr.realtor_id IS NOT NULL AS in_both_offices,
               a.agent_name,
               coalesce(a.email, mr.email) AS email,
               coalesce(a.phone, mr.phone) AS phone,
               coalesce(a.office_name, mr.office_name) AS office_name,
               coalesce(a.license_number, mr.license_number) AS license_number
        FROM clean_agent a
        LEFT JOIN merged_realtor mr ON mr.canonical_agent_id = a.agent_id
        UNION ALL
        SELECT r.realtor_id, 'franchise', FALSE, FALSE,
               r.agent_name, r.email, r.phone, r.office_name, r.license_number
        FROM clean_realtor r
        JOIN {STAGING}.map_agent m ON m.source_schema = 'franchise_office' AND m.source_id = r.realtor_id
        WHERE m.canonical_agent_id = r.realtor_id
        UNION ALL
        SELECT canonical_agent_id, 'franchise', TRUE, FALSE, agent_name, NULL, NULL, NULL, NULL
        FROM name_only
    )
    SELECT CAST(canonical_agent_id AS BIGINT) AS canonical_agent_id,
           CAST(source_office AS STRING) AS source_office,
           CAST(name_only AS BOOLEAN) AS name_only,
           CAST(in_both_offices AS BOOLEAN) AS in_both_offices,
           CAST(agent_name AS STRING) AS agent_name,
           CAST(email AS STRING) AS email,
           CAST(phone AS STRING) AS phone,
           CAST(office_name AS STRING) AS office_name,
           CAST(license_number AS STRING) AS license_number
    FROM all_agents
""")
counts(f"{STAGING}.stg_agent")
log_step("reconciliation", "staging.stg_agent", rows["canonical_agents"], rows[f"{STAGING}.stg_agent"])

# COMMAND ----------

# Step "reconciliation" -> staging.stg_viewing (section 6): every viewing and showing gets the canonical
# property and agent through the map tables. An event whose parent is missing (orphan, e.g. showing 3999
# -> unit 9999) or whose agent cannot be resolved is left out and counted; no unknown member is invented,
# so every row in stg_viewing points at an existing stg_property and stg_agent row.
spark.sql(f"""
    CREATE OR REPLACE TEMP VIEW events_all AS
    SELECT 'agency' AS source_office, v.viewing_id AS source_id,
           l.property_id AS source_property_id, mp.canonical_property_id,
           l.agent_id AS source_agent_id, ma.canonical_agent_id,
           v.viewing_ts, CAST(v.viewing_ts AS DATE) AS viewing_date,
           v.buyer_name, v.duration_minutes, v.offer_made, v.offered_price,
           l.asking_price AS price_at_viewing, v.viewing_status,
           CASE WHEN l.listing_id IS NULL THEN 'orphan_viewing_listing'
                WHEN mp.canonical_property_id IS NULL THEN 'orphan_listing_property'
                WHEN ma.canonical_agent_id IS NULL THEN 'orphan_listing_agent' END AS excluded_because
    FROM dedup_viewing v
    LEFT JOIN clean_listing l ON l.listing_id = v.listing_id
    LEFT JOIN {STAGING}.map_property mp ON mp.source_schema = 'agency_listings' AND mp.source_id = l.property_id
    LEFT JOIN {STAGING}.map_agent ma ON ma.source_schema = 'agency_listings' AND ma.source_id = l.agent_id
    UNION ALL
    SELECT 'franchise', s.showing_id, s.unit_id, mp.canonical_property_id,
           ua.source_agent_id, ua.canonical_agent_id,
           CAST(NULL AS TIMESTAMP), s.shown_date,
           p.prospect_name, s.duration_minutes, s.offer_made,
           CAST(NULL AS DECIMAL(12,2)), s.price_at_viewing, s.showing_status,
           CASE WHEN mp.canonical_property_id IS NULL THEN 'orphan_showing_unit'
                WHEN ua.canonical_agent_id IS NULL THEN 'unresolved_viewing' END
    FROM clean_showing s
    LEFT JOIN {STAGING}.map_property mp ON mp.source_schema = 'franchise_office' AND mp.source_id = s.unit_id
    LEFT JOIN unit_agent ua ON ua.unit_id = s.unit_id
    LEFT JOIN clean_prospect p ON p.prospect_id = s.prospect_id
""")
spark.sql(f"""
    CREATE OR REPLACE TABLE {STAGING}.stg_viewing AS
    SELECT CAST(source_office AS STRING) AS source_office,
           CAST(source_id AS BIGINT) AS source_id,
           CAST(source_property_id AS BIGINT) AS source_property_id,
           CAST(canonical_property_id AS BIGINT) AS canonical_property_id,
           CAST(source_agent_id AS BIGINT) AS source_agent_id,
           CAST(canonical_agent_id AS BIGINT) AS canonical_agent_id,
           CAST(viewing_ts AS TIMESTAMP) AS viewing_ts,
           CAST(viewing_date AS DATE) AS viewing_date,
           CAST(buyer_name AS STRING) AS buyer_name,
           CAST(duration_minutes AS INT) AS duration_minutes,
           CAST(offer_made AS BOOLEAN) AS offer_made,
           CAST(offered_price AS DECIMAL(12,2)) AS offered_price,
           CAST(price_at_viewing AS DECIMAL(12,2)) AS price_at_viewing,
           CAST(viewing_status AS STRING) AS viewing_status
    FROM events_all
    WHERE excluded_because IS NULL
""")

# Every event left out is one unresolved_viewing (contract section 10); the note gives the reason per row.
excluded = {r["excluded_because"]: r["n"] for r in spark.sql(
    "SELECT excluded_because, count(*) AS n FROM events_all "
    "WHERE excluded_because IS NOT NULL GROUP BY excluded_because ORDER BY excluded_because").collect()}
dq_counts.append(("unresolved_viewing", "staging.stg_viewing", sum(excluded.values())))

counts("events_all", f"{STAGING}.stg_viewing")
log_step("reconciliation", "staging.stg_viewing", rows["events_all"], rows[f"{STAGING}.stg_viewing"],
         "events left out: " + ", ".join(f"{n} {reason}" for reason, n in excluded.items()) if excluded else None)

# COMMAND ----------

# Write this run's logs (contract section 10). Both tables keep the history of every run.
# etl_step_log: replaceWhere replaces nothing but this run's own staging rows, so running staging again on
# the same bronze load (same run_id) keeps one row per step and table instead of logging them twice.
# dq_checks: appended, one row per check, also when failed_rows = 0 (the page then shows "passed").
(spark.createDataFrame(step_log, "step string, table_name string, rows_in bigint, rows_out bigint, note string")
      .select(F.lit(run_id).alias("run_id"), F.lit(run_ts).alias("run_ts"),
              "step", "table_name", "rows_in", "rows_out", "note")
      .write.mode("overwrite")
      .option("replaceWhere", f"run_id = '{run_id}' AND step IN ('typing', 'cleansing', 'dedup', 'reconciliation')")
      .saveAsTable(f"{STAGING}.etl_step_log"))
(spark.createDataFrame(dq_counts, "check_name string, table_name string, failed_rows bigint")
      .select("check_name", "table_name", "failed_rows", F.lit(run_ts).alias("run_ts"))
      .write.mode("append").saveAsTable(f"{STAGING}.dq_checks"))

failed = [f"{check} {table} {n}" for check, table, n in dq_counts if n]
print(f"run_id {run_id} | stg_property {rows[f'{STAGING}.stg_property']} | "
      f"stg_agent {rows[f'{STAGING}.stg_agent']} | stg_viewing {rows[f'{STAGING}.stg_viewing']} | "
      f"{len(step_log)} step rows, {len(dq_counts)} checks, failed: {', '.join(failed) or 'none'}")
