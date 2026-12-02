# Data Quality page (S2 Ahmed, Week 2 Task 5).
# Shows the ETL logs read live from the Databricks SQL warehouse: rows in and out per step,
# excluded columns, data quality tests and the time of the last run.
# Table and column names come from docs/staging_contract.md.
# Secrets come from st.secrets only ([databricks] host, http_path, token); they are never shown.
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from databricks import sql as databricks_sql

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/, where the shared ui.py lives
from ui import apply_theme, card, kpi_card, page_header  # noqa: E402  (import after the path is set)

st.set_page_config(layout="wide", page_title="Data Quality")
apply_theme()

CATALOG = "real_estate"
STEP_ORDER = ["bronze_load", "typing", "cleansing", "dedup", "reconciliation"]
NOT_BUILT = "Not built yet — created by the staging notebook (databricks/02_staging.py)."

page_header("Admin", "Data quality")
st.caption(
    "ETL logs from the Databricks warehouse (catalog real_estate): rows in and out per step, "
    "excluded columns and data quality tests. Results are cached for 60 seconds."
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

def last_run_time():
    # Latest staging run once the staging log exists; until then the latest bronze extract.
    if table_exists("staging", "etl_step_log"):
        df = run_query(f"SELECT max(run_ts) AS t FROM {CATALOG}.staging.etl_step_log")
        return df["t"][0], "latest ETL run (staging.etl_step_log)"
    df = run_query(f"SELECT max(run_at) AS t FROM {CATALOG}.bronze.etl_load_log")
    return df["t"][0], "bronze extract only (bronze.etl_load_log), staging not built yet"


def show_last_run():
    t, source = last_run_time()
    kpi_card("Last run (UTC)", "—" if pd.isna(t) else f"{t:%Y-%m-%d %H:%M}", f"Source: {source}", dark=True)


def show_step_counts():
    if not table_exists("staging", "etl_step_log"):
        st.info(NOT_BUILT)
        return
    # Latest run = the run_id of the most recent log row (bronze and staging share one run_id).
    df = run_query(f"""
        SELECT step, table_name, rows_in, rows_out, note
        FROM {CATALOG}.staging.etl_step_log
        WHERE run_id = (SELECT run_id FROM {CATALOG}.staging.etl_step_log
                        ORDER BY run_ts DESC LIMIT 1)
    """)
    # Number the steps ("1 bronze_load", "2 typing", ...) so table and chart follow the pipeline
    # order instead of the alphabet.
    df["step"] = df["step"].map(lambda s: f"{STEP_ORDER.index(s) + 1} {s}" if s in STEP_ORDER else s)
    df = df.sort_values(["step", "table_name"])
    st.dataframe(df, hide_index=True, width="stretch")
    # Chart: total rows in vs out per step (the table above has the per-table detail).
    st.bar_chart(df.groupby("step")[["rows_in", "rows_out"]].sum(), stack=False)


def show_excluded_columns():
    if not table_exists("staging", "excluded_columns"):
        st.info(NOT_BUILT)
        return
    df = run_query(f"""
        SELECT source_table, column_name, reason
        FROM {CATALOG}.staging.excluded_columns
        ORDER BY source_table, column_name
    """)
    st.write(f"{len(df)} columns excluded from {df['source_table'].nunique()} source tables.")
    st.dataframe(df, hide_index=True, width="stretch")


def show_dq_checks():
    if not table_exists("staging", "dq_checks"):
        st.info(NOT_BUILT)
        return
    # Latest run = all checks written with the most recent run_ts.
    df = run_query(f"""
        SELECT check_name, table_name, failed_rows, run_ts
        FROM {CATALOG}.staging.dq_checks
        WHERE run_ts = (SELECT max(run_ts) FROM {CATALOG}.staging.dq_checks)
        ORDER BY failed_rows DESC, check_name, table_name
    """)
    # Contract rule: failed_rows = 0 means the check passed.
    df.insert(0, "result", df["failed_rows"].map(lambda n: "✅ passed" if n == 0 else "❌ failed"))
    col_passed, col_failed = st.columns(2)
    with col_passed:
        kpi_card("Passed", int((df["failed_rows"] == 0).sum()), "checks with 0 failed rows")
    with col_failed:
        kpi_card("Failed", int((df["failed_rows"] > 0).sum()), "checks with failed rows")
    st.dataframe(df, hide_index=True, width="stretch")


def show_bronze_log():
    # Week 1 log written by databricks/02_extract_bronze.py: Supabase rows vs bronze rows per table.
    if not table_exists("bronze", "etl_load_log"):
        st.info("Not built yet — created by the bronze notebook (databricks/02_extract_bronze.py).")
        return
    df = run_query(f"""
        SELECT source_table, target_table, source_rows, bronze_rows, match
        FROM {CATALOG}.bronze.etl_load_log
        WHERE run_at = (SELECT max(run_at) FROM {CATALOG}.bronze.etl_load_log)
        ORDER BY source_table
    """)
    st.write(f"Latest extract: {df['source_rows'].sum()} source rows → {df['bronze_rows'].sum()} "
             f"bronze rows, {int(df['match'].sum())}/{len(df)} tables match.")
    st.dataframe(df, hide_index=True, width="stretch")
    st.bar_chart(df.set_index("source_table")[["source_rows", "bronze_rows"]], stack=False)


# --- Page ----------------------------------------------------------------------------------

if st.button("Refresh"):
    run_query.clear()  # forget cached results, so every section reads Databricks again

top_left, _ = st.columns([1, 3])
with top_left:
    _run(show_last_run)
# Full-width cards: the admin tables are wide.
run_section("1 · How many rows go in and out of each step? (latest run)", show_step_counts)
run_section("2 · Which columns are excluded, and why?", show_excluded_columns)
run_section("3 · Do the data quality tests pass? (latest run)", show_dq_checks)
run_section("4 · Does bronze match Supabase? (latest extract)", show_bronze_log)
