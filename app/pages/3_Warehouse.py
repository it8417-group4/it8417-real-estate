import time
import requests
import streamlit as st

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


def trigger_job():
    def wait_for_run(run_id, timeout=600):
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

    resp = requests.post(
        f"{cfg['host']}/api/2.1/jobs/run-now",
        headers={"Authorization": f"Bearer {cfg['token']}"},
        json={"job_id": int(cfg["job_id"])},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["run_id"]

def wait_for_run(run_id, timeout=180):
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

