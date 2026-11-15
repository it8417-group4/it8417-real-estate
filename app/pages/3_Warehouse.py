import time
import requests
import streamlit as st

st.title("Warehouse")

cfg = st.secrets["databricks"]


def get_last_run():
    resp = requests.post(
        f"{cfg['host']}/api/2.0/sql/statements",
        headers={"Authorization": f"Bearer {cfg['token']}"},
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


def trigger_job():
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
    before = get_last_run()
st.write("Last run (UTC):", before)

if st.button("Sync now"):
    t0 = time.time()
    with st.spinner("Running the job..."):
        run_id = trigger_job()
        result = wait_for_run(run_id)
    seconds = round(time.time() - t0)
    if result == "SUCCESS":
        after = get_last_run()
        st.success(f"Job finished in {seconds}s")
        st.write("Before:", before)
        st.write("After:", after)
    else:
        st.error(f"Job ended with: {result}")