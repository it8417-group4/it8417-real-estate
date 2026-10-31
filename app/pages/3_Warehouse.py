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


with st.spinner("Reading last run time (the warehouse may need to wake up)..."):
    st.write("Last run (UTC):", get_last_run())

if st.button("Sync now"):
    st.write("Button clicked")
