import time

import requests
import streamlit as st

st.title("Warehouse")

# Secrets live in Streamlit settings (Cloud) or .streamlit/secrets.toml (local), never in the repo:
# [databricks]
# host = "https://<workspace>.cloud.databricks.com"
# token = "<personal access token>"
# warehouse_id = "<SQL warehouse id>"
# job_id = "<sync test job id>"
try:
    cfg = st.secrets["databricks"]
except Exception:
    st.warning("Databricks secrets are not set ([databricks] section in secrets).")
    st.stop()

HEADERS = {"Authorization": f"Bearer {cfg['token']}"}
POLL_SECONDS = 5
MAX_WAIT_SECONDS = 600  # stop waiting after 10 min; the job keeps running in Databricks


def get_last_run():
    resp = requests.post(
        f"{cfg['host']}/api/2.0/sql/statements",
        headers=HEADERS,
        json={
            "warehouse_id": cfg["warehouse_id"],
            "statement": "SELECT max(run_time) FROM real_estate.gold.sync_test_log",
            "wait_timeout": "30s",
        },
        timeout=60,
    )
    resp.raise_for_status()
    body = resp.json()
    state = body["status"]["state"]
    if state != "SUCCEEDED":
        return f"query state: {state}"
    return body["result"]["data_array"][0][0]


def start_job():
    # Jobs API "run now": starts the job and returns its run_id immediately.
    resp = requests.post(
        f"{cfg['host']}/api/2.1/jobs/run-now",
        headers=HEADERS,
        json={"job_id": int(cfg["job_id"])},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["run_id"]


def wait_for_run(run_id, status):
    # Poll the run until Databricks reports it finished (or we give up waiting).
    deadline = time.time() + MAX_WAIT_SECONDS
    while time.time() < deadline:
        resp = requests.get(
            f"{cfg['host']}/api/2.1/jobs/runs/get",
            headers=HEADERS,
            params={"run_id": run_id},
            timeout=30,
        )
        resp.raise_for_status()
        state = resp.json()["state"]
        life_cycle = state["life_cycle_state"]
        status.update(label=f"Job run {run_id}: {life_cycle}")
        if life_cycle in ("TERMINATED", "SKIPPED", "INTERNAL_ERROR"):
            return state.get("result_state", life_cycle)
        time.sleep(POLL_SECONDS)
    return "TIMED_OUT_WAITING"


with st.spinner("Reading last run time (the warehouse may need to wake up)..."):
    st.write("Last run (UTC):", get_last_run())

if st.button("Sync now"):
    with st.status("Running sync job...", expanded=True) as status:
        before = get_last_run()
        started = time.perf_counter()
        run_id = start_job()
        result = wait_for_run(run_id, status)
        duration = time.perf_counter() - started
        after = get_last_run()
        status.update(
            label=f"Job finished: {result}",
            state="complete" if result == "SUCCESS" else "error",
        )

    col_before, col_after = st.columns(2)
    col_before.metric("Before (UTC)", str(before))
    col_after.metric("After (UTC)", str(after))
    st.write(f"Run duration (click to finished): {duration:.0f} s")
    if result == "SUCCESS" and after == before:
        st.warning("The job succeeded but the last run time did not change.")
