# Data Quality page (S2 Ahmed, Week 2 Task 5).
# Shows the ETL logs read live from the Databricks SQL warehouse: rows in and out per step,
# excluded columns, data quality tests and the time of the last run.
# Table and column names come from docs/staging_contract.md.
# Secrets come from st.secrets only ([databricks] host, http_path, token); they are never shown.
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st
from databricks import sql as databricks_sql

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/, where the shared ui.py lives
from ui import (apply_theme, card, chart_layout, highlight, insight, kpi_card, page_header,  # noqa: E402
                series, source, value_labels)

st.set_page_config(layout="wide", page_title="Data Quality")
apply_theme()

CATALOG = "real_estate"
STEP_ORDER = ["bronze_load", "typing", "cleansing", "dedup", "reconciliation"]
NOT_BUILT = "Not built yet — created by the staging notebook (databricks/02_staging.py)."

page_header(
    "Admin · Data quality",
    "Can we trust the numbers?",
    "ETL logs from the Databricks warehouse (catalog real_estate): rows in and out per step, "
    "excluded columns and data quality tests. Results are cached for 60 seconds.",
)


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
    st.stop()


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


def run_section(title, show_fn):
    # Each section is a card with its own spinner and its own error box, so one failing table
    # never breaks the rest of the page. Only the error TYPE is shown: messages can contain the
    # host name.
    with card(title):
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
# Plain names for the staging tables in the chart.
TABLE_NAMES = {"staging.stg_property": "Homes", "staging.stg_agent": "Agents", "staging.stg_viewing": "Viewings"}


def last_run_time():
    # Latest staging run once the staging log exists; until then the latest bronze extract.
    if table_exists("staging", "etl_step_log"):
        df = run_query(f"SELECT max(run_ts) AS t FROM {CATALOG}.staging.etl_step_log")
        return df["t"][0], "latest ETL run (staging.etl_step_log)"
    df = run_query(f"SELECT max(run_at) AS t FROM {CATALOG}.bronze.etl_load_log")
    return df["t"][0], "bronze extract only (bronze.etl_load_log), staging not built yet"


def show_last_run():
    t, source_name = last_run_time()
    # The date as the big value and the time in the note, so the card stays one line high.
    when = "" if pd.isna(t) else f"{t:%H:%M} UTC · "
    kpi_card("Last run", "—" if pd.isna(t) else f"{t:%d %b}", f"{when}Source: {source_name}", feature=True)


def show_tests_kpi():
    if not table_exists("staging", "dq_checks"):
        kpi_card("Tests passed", "—", "staging not built yet")
        return
    df = run_query(CHECKS_SQL)
    passed = int((df["failed_rows"] == 0).sum())
    kpi_card("Tests passed", f"{passed} / {len(df)}", f"{len(df) - passed} failed in the latest run", accent=True)


def show_bronze_kpi():
    if not table_exists("bronze", "etl_load_log"):
        kpi_card("Bronze matches Supabase", "—", "bronze not built yet")
        return
    df = run_query(BRONZE_SQL)
    kpi_card("Bronze matches Supabase", f"{int(df['match'].sum())} / {len(df)}",
             f"tables · {int(df['bronze_rows'].sum())} rows copied")


def show_removed_kpi():
    if not table_exists("staging", "etl_step_log"):
        kpi_card("Rows removed", "—", "staging not built yet")
        return
    df = run_query(STEP_LOG_SQL)
    removed = df[df["rows_in"] > df["rows_out"]]
    steps = ", ".join(sorted(removed["step"].unique()))
    kpi_card("Rows removed", f"{int((removed['rows_in'] - removed['rows_out']).sum())}",
             f"by {steps} (latest run)" if steps else "no step removed rows (latest run)")


def show_where_rows_change():
    if not table_exists("staging", "etl_step_log"):
        st.info(NOT_BUILT)
        return
    df = run_query(STEP_LOG_SQL)
    changed = df[df["rows_in"] != df["rows_out"]].copy()
    if changed.empty:
        st.info("Every step kept every row in the latest run.")
        return
    changed["change"] = changed["rows_out"] - changed["rows_in"]
    changed["name"] = [TABLE_NAMES.get(t, t) for t in changed["table_name"]]
    changed["row"] = [f"{name} · {step}" for name, step in zip(changed["name"], changed["step"])]
    changed["label"] = [f"{i} → {o} ({c:+d})".replace("-", "−") for i, o, c in
                        zip(changed["rows_in"], changed["rows_out"], changed["change"])]
    changed = changed.sort_values(["change", "row"])  # the biggest drop first
    order = changed["row"].tolist()
    # Dumbbell: a ring at rows in, a dot at rows out, joined by a line; the biggest drop in magenta.
    base = alt.Chart(changed).encode(y=alt.Y("row:N", title=None, sort=order, axis=alt.Axis(labelLimit=220)))
    x_in = alt.X("rows_in:Q", title="Rows (count)", scale=alt.Scale(zero=False, nice=True), axis=alt.Axis(tickCount=6))
    tips = [alt.Tooltip("table_name:N", title="Table"), alt.Tooltip("step:N", title="Step"),
            alt.Tooltip("rows_in:Q", title="Rows in"), alt.Tooltip("rows_out:Q", title="Rows out"),
            alt.Tooltip("note:N", title="Note")]
    line = series(base.mark_rule(strokeWidth=3), "other bars").encode(x=x_in, x2="rows_out:Q")
    ring = series(base.mark_point(filled=False, size=120, strokeWidth=2), "other bars").encode(x="rows_in:Q",
                                                                                               tooltip=tips)
    dot = highlight(base.mark_point(filled=True, size=120, opacity=1), "row", order[0],
                    others="main series").encode(x="rows_out:Q", tooltip=tips)
    labels = value_labels(base, align="left", dx=12).encode(x="rows_in:Q", text="label:N")
    chart = (line + ring + dot + labels).properties(height={"step": 46}, padding={"right": 120})
    st.altair_chart(chart_layout(chart))
    steps = list(dict.fromkeys(changed["step"]))
    parts = ", ".join(f"{-int(c)} {n.lower()}" for c, n in zip(changed["change"], changed["name"]) if c < 0)
    removed = -int(changed.loc[changed["change"] < 0, "change"].sum())
    rows_in = int(changed.loc[changed["change"] < 0, "rows_in"].sum())
    lead = f"Only **{steps[0]}** changes the row count" if len(steps) == 1 else f"**{', '.join(steps)}** change the row count"
    insight(f"{lead}: {removed} of {rows_in} rows removed ({parts}). Every other step keeps every row.")
    source("staging.etl_step_log (Databricks), latest run. Ring: rows in; dot: rows out.")


def show_step_counts():
    if not table_exists("staging", "etl_step_log"):
        st.info(NOT_BUILT)
        return
    df = run_query(STEP_LOG_SQL)
    # Number the steps ("1 bronze_load", "2 typing", ...) so the table follows the pipeline order
    # instead of the alphabet.
    df["step"] = df["step"].map(lambda s: f"{STEP_ORDER.index(s) + 1} {s}" if s in STEP_ORDER else s)
    df = df.sort_values(["step", "table_name"])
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
    df.insert(0, "result", df["failed_rows"].map(lambda n: "✅ passed" if n == 0 else "❌ failed"))
    st.dataframe(df, hide_index=True, width="stretch")
    source("staging.dq_checks (Databricks), latest run. A check passes with 0 failed rows.")


def show_bronze_log():
    if not table_exists("bronze", "etl_load_log"):
        st.info("Not built yet — created by the bronze notebook (databricks/02_extract_bronze.py).")
        return
    df = run_query(BRONZE_SQL)
    insight(f"Latest extract: {df['source_rows'].sum()} source rows → {df['bronze_rows'].sum()} "
            f"bronze rows, **{int(df['match'].sum())}/{len(df)} tables match**.")
    st.dataframe(df, hide_index=True, width="stretch")
    source("bronze.etl_load_log (Databricks), latest extract.")


# --- Page ----------------------------------------------------------------------------------

if st.button("Refresh"):
    run_query.clear()  # forget cached results, so every section reads Databricks again

# KPI row: the last run (feature card), then the three answers in one line each.
for column, show_fn in zip(st.columns(4), (show_last_run, show_tests_kpi, show_bronze_kpi, show_removed_kpi)):
    with column:
        _run(show_fn)
# Full-width cards: the admin tables are wide.
run_section("Where does the pipeline remove rows? (latest run)", show_where_rows_change)
run_section("How many rows go in and out of each step? (latest run)", show_step_counts)
run_section("Which columns are excluded, and why?", show_excluded_columns)
run_section("Do the data quality tests pass? (latest run)", show_dq_checks)
run_section("Does bronze match Supabase? (latest extract)", show_bronze_log)
