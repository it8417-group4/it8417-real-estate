# Data Quality page (S2 Ahmed, Week 2 Task 5).
# Shows the ETL logs read live from the Databricks SQL warehouse: data quality tests, the time of the
# last run, rows in and out per step and excluded columns, and follows one real home through the three
# layers (bronze, staging and gold).
# Table and column names come from docs/staging_contract.md.
# Secrets come from st.secrets only ([databricks] host, http_path, token); they are never shown.
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from databricks import sql as databricks_sql

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/, where the shared ui.py lives
from ui import (STORY_HOME, STORY_UNIT, apply_theme, card, chart_layout, count_label, insight, label,  # noqa: E402
                next_page, page_header, source, stat_strip, stop_page, story)
from visuals import channel, layer_track  # noqa: E402

st.set_page_config(layout="wide", page_icon=":material/window:", page_title="Data Quality")
apply_theme()

CATALOG = "real_estate"
STEP_ORDER = ["bronze_load", "typing", "cleansing", "dedup", "reconciliation"]
NOT_BUILT = "Not built yet — created by the staging notebook (databricks/02_staging.py)."

page_header(
    "For the data administrator",
    "Can we trust the numbers?",
    "The ETL writes a log of every run in Databricks (catalog real_estate): the rows in and out of each step, the "
    "columns left out and the data quality tests. Results are cached for 60 seconds, the three layers for 5 minutes.",
)
story(3, "Two offices typed the same flat in two ways. Here the two records are cleaned and become one home.")


# --- Secrets and connection ----------------------------------------------------------------

def secret(*path):
    # Same helper as app/Home.py: look up a secret, e.g. secret("databricks", "host").
    # Returns None if it is missing or still a "<placeholder>" from secrets.toml.example.
    try:
        value = st.secrets
        for key in path:
            value = value[key]
    except Exception:  # no secrets file, missing key or missing [databricks] section
        return None
    if not value or str(value).startswith("<"):
        return None
    return value


HOST = secret("databricks", "host")
HTTP_PATH = secret("databricks", "http_path")
TOKEN = secret("databricks", "token")

if not (HOST and HTTP_PATH and TOKEN):
    st.warning("Databricks is not configured: set host, http_path and token "
               "in the [databricks] section of the Streamlit secrets.")
    stop_page()


@st.cache_resource
def get_connection():
    # One connection for the whole app, reused on every rerun.
    # server_hostname must be the bare host, so strip "https://" (the secret is the full URL).
    # A stopped serverless warehouse can take up to a minute to start, so retry for 60 s.
    return databricks_sql.connect(
        server_hostname=HOST.removeprefix("https://").removeprefix("http://").rstrip("/"),
        http_path=HTTP_PATH,
        access_token=TOKEN,
        _retry_stop_after_attempts_duration=60,
    )


def fetch(sql):
    # Run one query on the shared connection and return the rows as a DataFrame.
    with get_connection().cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()
        columns = [col[0] for col in cur.description]
    return pd.DataFrame([list(row) for row in rows], columns=columns)


@st.cache_data(ttl=60, show_spinner=False)
def run_query(sql):
    # Cached for 60 s per SQL text, so reruns (every click) do not query the warehouse again.
    # Errors are never cached. If the cached connection has expired, open a new one and retry once.
    try:
        return fetch(sql)
    except Exception:
        get_connection.clear()
        return fetch(sql)


def table_exists(schema, name):
    # Metadata lookup only (no table data is read), cached through run_query like every query.
    # SHOW TABLES returns one row if the table exists and no rows if it does not.
    return not run_query(f"SHOW TABLES IN {CATALOG}.{schema} LIKE '{name}'").empty


def run_section(title, show_fn, feature=False):
    # Each section is a card with its own spinner and its own error box, so one failing table
    # never breaks the rest of the page. Only the error TYPE is shown: messages can contain the
    # host name.
    with card(title, feature=feature):
        _run(show_fn)


def _run(show_fn):
    try:
        with st.spinner("Reading from Databricks (the SQL warehouse may need up to a minute to start)..."):
            show_fn()
    except Exception as e:
        st.error(f"This section could not be loaded ({type(e).__name__}). Try Refresh in a minute.")


# --- Sections ------------------------------------------------------------------------------
# The KPI row and the sections share these queries; run_query caches each SQL text, so a number
# in the KPI row and its table below come from one round trip.

# Latest run = the run_id of the most recent log row (bronze and staging share one run_id).
STEP_LOG_SQL = f"""
    SELECT step, table_name, rows_in, rows_out, note
    FROM {CATALOG}.staging.etl_step_log
    WHERE run_id = (SELECT run_id FROM {CATALOG}.staging.etl_step_log
                    ORDER BY run_ts DESC LIMIT 1)
"""
# Latest run = all checks written with the most recent run_ts.
CHECKS_SQL = f"""
    SELECT check_name, table_name, failed_rows, run_ts
    FROM {CATALOG}.staging.dq_checks
    WHERE run_ts = (SELECT max(run_ts) FROM {CATALOG}.staging.dq_checks)
    ORDER BY failed_rows DESC, check_name, table_name
"""
# Week 1 log written by databricks/02_extract_bronze.py: Supabase rows vs bronze rows per table.
BRONZE_SQL = f"""
    SELECT source_table, target_table, source_rows, bronze_rows, match
    FROM {CATALOG}.bronze.etl_load_log
    WHERE run_at = (SELECT max(run_at) FROM {CATALOG}.bronze.etl_load_log)
    ORDER BY source_table
"""

# --- One home through the three layers -----------------------------------------------------
# Bronze, staging and gold are read with one query: a row per layer with the layer's own row count and
# what it holds about the home of the story. The franchise record is followed, because it is stored as
# raw text; its last showing gives the date and the offer. A home that is missing from a layer gives NULL.

B, S, G = f"{CATALOG}.bronze", f"{CATALOG}.staging", f"{CATALOG}.gold"
LAYERS_SQL = f"""
WITH raw_viewings AS (
  SELECT 'agency' AS office, v.viewing_id AS id, v.offer_made AS offer
  FROM {B}.agency_listings__viewing v JOIN {B}.agency_listings__listing l ON l.listing_id = v.listing_id
  WHERE l.property_id = {STORY_HOME}
  UNION ALL
  SELECT 'franchise', showing_id, NULL FROM {B}.franchise_office__showing WHERE unit_id = {STORY_UNIT}
)
SELECT 'bronze' AS layer,
  (SELECT count(*) FROM {B}.agency_listings__property) + (SELECT count(*) FROM {B}.agency_listings__agent)
  + (SELECT count(*) FROM {B}.agency_listings__listing) + (SELECT count(*) FROM {B}.agency_listings__viewing)
  + (SELECT count(*) FROM {B}.franchise_office__unit) + (SELECT count(*) FROM {B}.franchise_office__realtor)
  + (SELECT count(*) FROM {B}.franchise_office__showing) + (SELECT count(*) FROM {B}.franchise_office__prospect) AS layer_rows,
  8 AS layer_tables,
  (SELECT count(*) FROM {B}.agency_listings__property WHERE property_id = {STORY_HOME})
  + (SELECT count(*) FROM {B}.franchise_office__unit WHERE unit_id = {STORY_UNIT}) AS records,
  (SELECT count(*) FROM raw_viewings WHERE office = 'agency') AS agency_viewings,
  (SELECT count(*) FROM raw_viewings WHERE office = 'franchise') AS franchise_viewings,
  (SELECT max(street_address) FROM {B}.franchise_office__unit WHERE unit_id = {STORY_UNIT}) AS address,
  (SELECT max(property_type) FROM {B}.franchise_office__unit WHERE unit_id = {STORY_UNIT}) AS type,
  (SELECT CAST(max(asking_price) AS STRING) FROM {B}.franchise_office__unit WHERE unit_id = {STORY_UNIT}) AS price,
  (SELECT CAST(max_by(shown_at, showing_id) AS STRING) FROM {B}.franchise_office__showing WHERE unit_id = {STORY_UNIT}) AS seen,
  (SELECT CAST(max_by(offer_made, showing_id) AS STRING) FROM {B}.franchise_office__showing WHERE unit_id = {STORY_UNIT}) AS offer
UNION ALL
SELECT 'staging',
  (SELECT count(*) FROM {S}.stg_property) + (SELECT count(*) FROM {S}.stg_agent) + (SELECT count(*) FROM {S}.stg_viewing), 3,
  (SELECT count(*) FROM {S}.stg_property WHERE canonical_property_id IN ({STORY_HOME}, {STORY_UNIT})),
  (SELECT count(*) FROM {S}.stg_viewing WHERE canonical_property_id = {STORY_HOME} AND source_office = 'agency'),
  (SELECT count(*) FROM {S}.stg_viewing WHERE canonical_property_id = {STORY_HOME} AND source_office = 'franchise'),
  (SELECT max(address) FROM {S}.stg_property WHERE canonical_property_id = {STORY_HOME}),
  (SELECT max(property_type) FROM {S}.stg_property WHERE canonical_property_id = {STORY_HOME}),
  (SELECT CAST(max(asking_price) AS STRING) FROM {S}.stg_property WHERE canonical_property_id = {STORY_HOME}),
  (SELECT CAST(max_by(viewing_date, source_id) AS STRING) FROM {S}.stg_viewing
    WHERE source_office = 'franchise' AND source_property_id = {STORY_UNIT}),
  (SELECT CAST(max_by(offer_made, source_id) AS STRING) FROM {S}.stg_viewing
    WHERE source_office = 'franchise' AND source_property_id = {STORY_UNIT})
UNION ALL
SELECT 'gold',
  (SELECT count(*) FROM {G}.fact_viewing) + (SELECT count(*) FROM {G}.dim_property) + (SELECT count(*) FROM {G}.dim_agent)
  + (SELECT count(*) FROM {G}.dim_office) + (SELECT count(*) FROM {G}.dim_date), 5,
  (SELECT count(*) FROM {G}.dim_property WHERE canonical_property_id IN ({STORY_HOME}, {STORY_UNIT})),
  (SELECT count(*) FROM {G}.fact_viewing f JOIN {G}.dim_property p ON p.property_key = f.property_key
    WHERE p.canonical_property_id = {STORY_HOME} AND f.source_office = 'agency'),
  (SELECT count(*) FROM {G}.fact_viewing f JOIN {G}.dim_property p ON p.property_key = f.property_key
    WHERE p.canonical_property_id = {STORY_HOME} AND f.source_office = 'franchise'),
  (SELECT max(address) FROM {G}.dim_property WHERE canonical_property_id = {STORY_HOME}),
  (SELECT max(property_type) FROM {G}.dim_property WHERE canonical_property_id = {STORY_HOME}),
  (SELECT CAST(max(asking_price) AS STRING) FROM {G}.dim_property WHERE canonical_property_id = {STORY_HOME}),
  (SELECT CAST(max_by(d.full_date, f.source_id) AS STRING) FROM {G}.fact_viewing f
    JOIN {G}.dim_property p ON p.property_key = f.property_key JOIN {G}.dim_date d ON d.date_key = f.date_key
    WHERE p.canonical_property_id = {STORY_HOME} AND f.source_office = 'franchise'),
  (SELECT CAST(max_by(f.offer_made, f.source_id) AS STRING) FROM {G}.fact_viewing f
    JOIN {G}.dim_property p ON p.property_key = f.property_key
    WHERE p.canonical_property_id = {STORY_HOME} AND f.source_office = 'franchise')
"""

# (key, name, short note, what the layer does, table of the sample, its query). The samples leave out
# buyers' names, staff notes and other personal or internal columns, like the rest of the app.
LAYERS = [
    ("bronze", "Bronze", "as typed", "Bronze keeps an exact copy of both offices' tables, mistakes included.",
     "bronze.franchise_office__unit", f"""
        SELECT unit_id, street_address, city, property_type, bedrooms, asking_price
        FROM {B}.franchise_office__unit WHERE unit_id BETWEEN {STORY_UNIT} - 2 AND {STORY_UNIT} + 2 ORDER BY unit_id"""),
    ("staging", "Staging (Silver)", "cleaned", "Staging gives every value a real type and one spelling, and joins records of the same home.",
     "staging.stg_property", f"""
        SELECT canonical_property_id, address, city, property_type, bedrooms, asking_price, in_both_offices
        FROM {S}.stg_property WHERE canonical_property_id BETWEEN {STORY_HOME} - 2 AND {STORY_HOME} + 2
        ORDER BY canonical_property_id"""),
    ("gold", "Gold", "ready for questions", "Gold arranges the clean rows as a star: each viewing points to its home, agent, office and date.",
     "gold.fact_viewing", f"""
        SELECT f.property_key, f.date_key, f.office_key, f.agent_key, f.duration_minutes, f.offer_made, f.offered_price
        FROM {G}.fact_viewing f JOIN {G}.dim_property p ON p.property_key = f.property_key
        WHERE p.canonical_property_id = {STORY_HOME} ORDER BY f.date_key"""),
]


@st.cache_data(ttl=300, show_spinner=False)
def layer_query(sql):
    # The layers change only when the ETL job runs, so they are kept for 5 minutes (the Warehouse page
    # clears every cache after a sync).
    return run_query(sql)


def removed_text():
    # What the staging step took out, from the step log: "6 homes, 4 agents and 3 viewings".
    df = run_query(STEP_LOG_SQL)
    names = {"staging.stg_property": "home", "staging.stg_agent": "agent", "staging.stg_viewing": "viewing"}
    cut = {r.table_name: int(r.rows_in - r.rows_out) for r in df.itertuples() if r.step == "dedup"}
    parts = [count_label(cut[table], name) for table, name in names.items() if cut.get(table)]
    return sum(cut.values()), " and ".join([", ".join(parts[:-1]), parts[-1]] if len(parts) > 1 else parts)


@st.fragment
def show_layers():
    # A fragment: choosing a layer redraws this section only.
    with card(f"What happens to home {STORY_HOME} on its way to the warehouse?", feature=True):
        names = {key: name for key, name, *_ in LAYERS}
        chosen = st.segmented_control("Choose a layer", list(names), format_func=names.get, default="bronze",
                                      required=True, key="layer")
        _run(lambda: show_layer(chosen))


def show_layer(chosen):
    found = {row["layer"]: row for row in layer_query(LAYERS_SQL).to_dict("records")}
    at = [key for key, *_ in LAYERS].index(chosen)
    which = (f"this home is unit {STORY_UNIT}", f"this home is {STORY_HOME}", "the viewings of this home")[at]
    _, name, _, does, table, sample_sql = LAYERS[at]
    row = found[chosen]
    before = found[LAYERS[at - 1][0]] if at else None
    agency, franchise = int(row["agency_viewings"]), int(row["franchise_viewings"])
    if chosen == "bronze":
        changed = "Nothing changes yet: this is the first layer, copied from Supabase."
    elif chosen == "staging":
        removed, parts = removed_text()
        changed = (f"Text becomes dates, numbers and true or false. {parts} were stored twice, so {removed} rows go."
                   if removed else "Text becomes dates, numbers and true or false. No row was stored twice.")
        changed += " Listing and prospect rows are joined into the viewings."
    else:
        kept = agency + franchise == int(before["agency_viewings"]) + int(before["franchise_viewings"])
        changed = ("No value is cleaned again. " + ("This home keeps every viewing, " if kept else "The number of viewings changes, ")
                   + "and offices and dates get tables of their own.")
    insight(f"**{does.split(' ', 1)[0]}** {does.split(' ', 1)[1]}")
    stat_strip([
        {"label": f"Rows in {name}", "value": int(row["layer_rows"]), "hot": True, "note": f"in {int(row['layer_tables'])} tables"},
        {"label": f"Records of home {STORY_HOME}", "value": int(row["records"]) or "None",
         "note": f"agency {STORY_HOME} and franchise {STORY_UNIT}" if int(row["records"]) > 1 else
                 "one home for both offices" if int(row["records"]) else "this home is not in this layer"},
        {"label": "Viewings of this home", "value": agency + franchise, "note": f"{agency} from the agency, {franchise} from the franchise"},
    ])
    st.html(f'<p class="ui-story"><b>{"Start" if at == 0 else "What changed"}</b>{changed}</p>')

    def shown(value, quote=False):
        # Raw text in quotation marks, so spaces at both ends can be seen; NULL stays missing.
        return None if value is None or pd.isna(value) else f"“{value}”" if quote else str(value)

    def money(value):
        return None if value is None or pd.isna(value) else f"{float(value):,.0f} BHD"

    b, s, g = found.get("bronze", {}), found.get("staging", {}), found.get("gold", {})
    layer_track([(key, name, note) for key, name, note, *_ in LAYERS], [
        ("Address", {"bronze": (shown(b.get("address"), True), "unit.street_address, text"),
                     "staging": (shown(s.get("address")), "stg_property.address, matched"),
                     "gold": (shown(g.get("address")), "dim_property.address")}),
        ("Type", {"bronze": (shown(b.get("type"), True), "unit.property_type, text"),
                  "staging": (shown(s.get("type")), "stg_property.property_type"),
                  "gold": (shown(g.get("type")), "dim_property.property_type")}),
        ("Asking price", {"bronze": (shown(b.get("price"), True), "unit.asking_price, text"),
                          "staging": (money(s.get("price")), "stg_property.asking_price, decimal"),
                          "gold": (money(g.get("price")), "dim_property.asking_price")}),
        ("Last franchise viewing", {"bronze": (shown(b.get("seen"), True), "showing.shown_at, text"),
                                    "staging": (shown(s.get("seen")), "stg_viewing.viewing_date, date"),
                                    "gold": (shown(g.get("seen")), "dim_date.full_date")}),
        ("Offer at that viewing", {"bronze": (shown(b.get("offer"), True), "showing.offer_made, text"),
                                   "staging": (shown(s.get("offer")), "stg_viewing.offer_made, true or false"),
                                   "gold": (shown(g.get("offer")), "fact_viewing.offer_made")}),
    ], chosen)
    label(f"Real rows from {table} ({which})")
    st.dataframe(layer_query(sample_sql), hide_index=True, width="stretch", alt=f"Sample rows from {table}")
    source("bronze, staging and gold (Databricks), read live and kept for 5 minutes. The franchise record is followed "
           "because it is stored as text. Staging matches it to the agency record by address and keeps the agency spelling.")


def last_run_time():
    # Latest staging run once the staging log exists; until then the latest bronze extract.
    if table_exists("staging", "etl_step_log"):
        df = run_query(f"SELECT max(run_ts) AS t FROM {CATALOG}.staging.etl_step_log")
        return df["t"][0], "latest ETL run (staging.etl_step_log)"
    df = run_query(f"SELECT max(run_at) AS t FROM {CATALOG}.bronze.etl_load_log")
    return df["t"][0], "bronze extract only (bronze.etl_load_log), staging not built yet"


def show_key_figures():
    # The last run and the three answers, from the same cached queries as the sections below.
    t, source_name = last_run_time()
    items = [{"label": "Last run", "value": "—" if pd.isna(t) else f"{t:%d %b}",
              "note": ("" if pd.isna(t) else f"{t:%H:%M} UTC, ") + source_name}]
    if table_exists("staging", "dq_checks"):
        df = run_query(CHECKS_SQL)
        passed = int((df["failed_rows"] == 0).sum())
        items.append({"label": "Tests passed", "value": f"{passed} of {len(df)}", "hot": True,
                      "note": f"{len(df) - passed} failed in the latest run"})
    else:
        items.append({"label": "Tests passed", "value": "—", "note": "staging not built yet"})
    if table_exists("bronze", "etl_load_log"):
        df = run_query(BRONZE_SQL)
        items.append({"label": "Bronze matches Supabase", "value": f"{int(df['match'].sum())} of {len(df)}",
                      "note": f"tables, {int(df['bronze_rows'].sum())} rows copied"})
    else:
        items.append({"label": "Bronze matches Supabase", "value": "—", "note": "bronze not built yet"})
    if table_exists("staging", "etl_step_log"):
        df = run_query(STEP_LOG_SQL)
        removed = df[df["rows_in"] > df["rows_out"]]
        steps = ", ".join(sorted(removed["step"].unique()))
        items.append({"label": "Rows removed", "value": int((removed["rows_in"] - removed["rows_out"]).sum()),
                      "note": f"by {steps} in the latest run" if steps else "no step removed rows"})
    else:
        items.append({"label": "Rows removed", "value": "—", "note": "staging not built yet"})
    stat_strip(items)


def show_channel():
    if not table_exists("staging", "etl_step_log"):
        st.info(NOT_BUILT)
        return
    df = run_query(STEP_LOG_SQL)
    chart, cuts = channel(df)
    st.altair_chart(chart_layout(chart))
    if cuts:
        steps = list(dict.fromkeys(c["step"] for c in cuts))
        removed, rows_in = sum(c["before"] - c["after"] for c in cuts), sum(c["before"] for c in cuts)
        parts = ", ".join(f"{c['before'] - c['after']} {c['name'].lower()}"
                          for c in sorted(cuts, key=lambda c: c["after"] - c["before"]))
        lead = (f"Only **{steps[0]}** changes the row count" if len(steps) == 1
                else f"**{', '.join(steps)}** change the row count")
        insight(f"{lead}: {removed} of {rows_in} rows are duplicates and leave the channel ({parts}). "
                "Every other step keeps every row.")
    else:
        insight("Every step kept every row in the latest run.")
    source("staging.etl_step_log (Databricks), latest run. The width of a band is its number of rows. Homes = property "
           "and unit, agents = agent and realtor, viewings = viewing and showing; listing and prospect rows are "
           "joined into the viewings.")


def show_step_counts():
    if not table_exists("staging", "etl_step_log"):
        st.info(NOT_BUILT)
        return
    df = run_query(STEP_LOG_SQL)
    # Number the steps ("1 bronze_load", "2 typing", ...) so the table follows the pipeline order
    # instead of the alphabet.
    df["step"] = df["step"].map(lambda s: f"{STEP_ORDER.index(s) + 1} {s}" if s in STEP_ORDER else s)
    df = df.sort_values(["step", "table_name"])
    df["note"] = df["note"].fillna("")
    st.dataframe(df, hide_index=True, width="stretch")
    source("staging.etl_step_log (Databricks), latest run, one row per step and table.")


def show_excluded_columns():
    if not table_exists("staging", "excluded_columns"):
        st.info(NOT_BUILT)
        return
    df = run_query(f"""
        SELECT source_table, column_name, reason
        FROM {CATALOG}.staging.excluded_columns
        ORDER BY source_table, column_name
    """)
    insight(f"**{len(df)} columns** excluded from {df['source_table'].nunique()} source tables.")
    st.dataframe(df, hide_index=True, width="stretch")
    source("staging.excluded_columns (Databricks).")


def show_dq_checks():
    if not table_exists("staging", "dq_checks"):
        st.info(NOT_BUILT)
        return
    df = run_query(CHECKS_SQL).copy()
    # Contract rule: failed_rows = 0 means the check passed.
    df.insert(0, "result", df["failed_rows"].map(lambda n: "✓ passed" if n == 0 else "✕ failed"))
    passed = int((df["failed_rows"] == 0).sum())
    insight(f"**{passed} of {len(df)} tests pass.** They look for duplicate keys, orphans and unresolved events.")
    st.dataframe(df, hide_index=True, width="stretch")
    source("staging.dq_checks (Databricks), latest run. A check passes with 0 failed rows.")


def show_bronze_log():
    if not table_exists("bronze", "etl_load_log"):
        st.info("Not built yet — created by the bronze notebook (databricks/02_extract_bronze.py).")
        return
    df = run_query(BRONZE_SQL)
    insight(f"Latest extract: {df['source_rows'].sum()} source rows → {df['bronze_rows'].sum()} "
            f"bronze rows, **{int(df['match'].sum())}/{len(df)} tables match**.")
    df = df[["source_table", "source_rows", "bronze_rows", "match", "target_table"]]  # the counts first
    st.dataframe(df, hide_index=True, width="stretch")
    source("bronze.etl_load_log (Databricks), latest extract.")


# --- Page ----------------------------------------------------------------------------------

if st.button("Refresh"):
    run_query.clear()  # forget cached results, so every section reads Databricks again
    layer_query.clear()

_run(show_key_figures)
show_layers()
run_section("Where does the pipeline take rows out? (latest run)", show_channel)
left, right = st.columns([1.3, 1], gap="large")  # the tests have the longer names
with left:
    run_section("Do the data quality tests pass? (latest run)", show_dq_checks)
with right:
    run_section("Does bronze match Supabase? (latest extract)", show_bronze_log)
run_section("Which columns are left out, and why?", show_excluded_columns)
run_section("How many rows go in and out of each step? (latest run)", show_step_counts)
next_page("pages/3_Warehouse.py", "Warehouse", "What does the manager learn from the clean data?")
