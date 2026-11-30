import sys
import time
from pathlib import Path
import requests
import streamlit as st
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/, where the shared ui.py lives
from ui import apply_theme  # noqa: E402  (import after the path is set)

st.set_page_config(layout="wide", page_title="Warehouse")
apply_theme()

st.title("Warehouse")

cfg = st.secrets["databricks"]

COUNTS_SQL = """
SELECT
  (SELECT count(*) FROM real_estate.bronze.agency_listings__agent)
+ (SELECT count(*) FROM real_estate.bronze.agency_listings__listing)
+ (SELECT count(*) FROM real_estate.bronze.agency_listings__property)
+ (SELECT count(*) FROM real_estate.bronze.agency_listings__viewing)
+ (SELECT count(*) FROM real_estate.bronze.franchise_office__prospect)
+ (SELECT count(*) FROM real_estate.bronze.franchise_office__realtor)
+ (SELECT count(*) FROM real_estate.bronze.franchise_office__showing)
+ (SELECT count(*) FROM real_estate.bronze.franchise_office__unit) AS bronze_total,
  (SELECT count(*) FROM real_estate.staging.stg_viewing) AS stg_viewing,
  (SELECT count(*) FROM real_estate.gold.fact_viewing) AS fact_viewing,
  (SELECT max(run_ts) FROM real_estate.staging.etl_step_log) AS last_run
"""

LABELS = ["Bronze rows (8 tables)", "stg_viewing", "fact_viewing", "Last run (UTC)"]


def run_query(sql):
    """Run one SQL query on the Databricks SQL warehouse (statements API)
    and return its first result row as a list. Raises an error if the
    query does not succeed."""
    resp = requests.post(
        f"{cfg['host']}/api/2.0/sql/statements",
        headers={"Authorization": f"Bearer {cfg['token']}"},
        json={"warehouse_id": cfg["warehouse_id"], "statement": sql, "wait_timeout": "30s"},
        timeout=60,
    )
    resp.raise_for_status()
    body = resp.json()
    state = body["status"]["state"]
    if state != "SUCCEEDED":
        raise RuntimeError(f"query state: {state}")
    return body["result"]["data_array"][0]


OFFICE_SQL = """
SELECT o.office_name,
       count(*) AS viewings,
       sum(CASE WHEN f.offer_made THEN 1 ELSE 0 END) AS offers
FROM real_estate.gold.fact_viewing f
JOIN real_estate.gold.dim_office o ON o.office_key = f.office_key
GROUP BY o.office_name
ORDER BY o.office_name
"""


def run_query_all(sql):
    """Same call as run_query, but returns every result row.
    Used for the viewings-by-office chart."""
    resp = requests.post(
        f"{cfg['host']}/api/2.0/sql/statements",
        headers={"Authorization": f"Bearer {cfg['token']}"},
        json={"warehouse_id": cfg["warehouse_id"], "statement": sql, "wait_timeout": "30s"},
        timeout=60,
    )
    resp.raise_for_status()
    body = resp.json()
    state = body["status"]["state"]
    if state != "SUCCEEDED":
        raise RuntimeError(f"query state: {state}")
    return body["result"]["data_array"]


def trigger_job():
    """Start the Databricks job sama_sync_now with the Jobs API run-now call.
    Returns the run_id only; it does not wait for the job to finish."""
    resp = requests.post(
        f"{cfg['host']}/api/2.1/jobs/run-now",
        headers={"Authorization": f"Bearer {cfg['token']}"},
        json={"job_id": int(cfg["job_id"])},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["run_id"]


def wait_for_run(run_id, timeout=600):
    """Poll the Jobs API runs/get every 3 seconds until the run is
    TERMINATED, SKIPPED or INTERNAL_ERROR. Returns the result state
    (e.g. SUCCESS), or "TIMEOUT" after 600 seconds. A timeout only stops
    the page waiting; the job keeps running in Databricks."""
    start = time.time()
    while time.time() - start < timeout:
        resp = requests.get(
            f"{cfg['host']}/api/2.1/jobs/runs/get",
            headers={"Authorization": f"Bearer {cfg['token']}"},
            params={"run_id": run_id},
            timeout=60,
        )
        resp.raise_for_status()
        state = resp.json()["state"]
        if state["life_cycle_state"] in ("TERMINATED", "SKIPPED", "INTERNAL_ERROR"):
            return state.get("result_state", state["life_cycle_state"])
        time.sleep(3)
    return "TIMEOUT"


with st.spinner("Reading last run time (the warehouse may need to wake up)..."):
    before = run_query(COUNTS_SQL)
st.table({"": LABELS, "Now": before})

if "running" not in st.session_state:
    st.session_state.running = False
if "result" not in st.session_state:
    st.session_state.result = None


def on_sync_click():
    """Button callback: sets the running flag, which greys out the Sync now
    button so a second run cannot be started during a run."""
    st.session_state.running = True


st.button("Sync now", disabled=st.session_state.running, on_click=on_sync_click)

if st.session_state.running:
    t0 = time.time()
    try:
        with st.spinner("Running the job (about 6 minutes)..."):
            run_id = trigger_job()
            outcome = wait_for_run(run_id, timeout=600)
        if outcome == "SUCCESS":
            after = run_query(COUNTS_SQL)
            st.session_state.result = ("ok", round(time.time() - t0), before, after)
        else:
            st.session_state.result = ("fail", outcome)
    except Exception as e:
        st.session_state.result = ("error", type(e).__name__)
    finally:
        st.session_state.running = False
    st.rerun()

res = st.session_state.result
if res:
    if res[0] == "ok":
        st.success(f"Job finished in {res[1]}s")
        st.table({"": LABELS, "Before": res[2], "After": res[3]})
    elif res[0] == "fail":
        st.error(f"Job ended with: {res[1]}")
    else:
        st.error(f"Sync failed: {res[1]}")

st.subheader("Viewings by office")
choice = st.selectbox("Office", ["combined", "agency", "franchise"])
rows = run_query_all(OFFICE_SQL)
data = [{"office": r[0], "viewings": int(r[1]), "offers": int(r[2])} for r in rows]
if choice != "combined":
    data = [d for d in data if d["office"] == choice]
df = pd.DataFrame(data).set_index("office")
st.bar_chart(df["viewings"])
st.table(df)