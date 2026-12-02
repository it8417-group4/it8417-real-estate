import sys
import time
from pathlib import Path
import requests
import streamlit as st
import pandas as pd
import altair as alt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/, where the shared ui.py lives
from ui import apply_theme, card, chart_layout, highlight, page_header, value_labels  # noqa: E402

st.set_page_config(layout="wide", page_title="Warehouse")
apply_theme()

page_header("Warehouse", "How are viewings going?")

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


# --- Charts for website users (gold) -------------------------------------------------------
# Each chart reads gold through the same statements API (run_query_all), cached for 5 minutes,
# and shows its own error message, so the rest of the page loads while the warehouse starts.
# Offer rate = offers / viewings, both counted on Completed viewings only; blank for 0 Completed.

G = "real_estate.gold"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

MONTHLY_SQL = f"""
SELECT d.year, d.month, o.office_name, count(*) AS viewings,
       (SELECT max(d2.full_date) FROM {G}.fact_viewing f2
        JOIN {G}.dim_date d2 ON d2.date_key = f2.date_key) AS last_date
FROM {G}.fact_viewing f
JOIN {G}.dim_date d ON d.date_key = f.date_key
JOIN {G}.dim_office o ON o.office_key = f.office_key
WHERE f.viewing_status = 'Completed'
GROUP BY d.year, d.month, o.office_name
ORDER BY d.year, d.month, o.office_name
"""

OFFER_RATE_SQL = f"""
SELECT d.year, d.month,
       count_if(f.viewing_status = 'Completed') AS completed,
       count_if(f.viewing_status = 'Completed' AND f.offer_made) AS offers
FROM {G}.fact_viewing f
JOIN {G}.dim_date d ON d.date_key = f.date_key
GROUP BY d.year, d.month
ORDER BY d.year, d.month
"""

AGENT_SQL = f"""
SELECT a.agent_name, a.office_name AS branch,
       count(f.agent_key) AS viewings,
       count_if(f.viewing_status = 'Completed') AS completed,
       count_if(f.viewing_status = 'Completed' AND f.offer_made) AS offers
FROM {G}.dim_agent a
LEFT JOIN {G}.fact_viewing f ON f.agent_key = a.agent_key
GROUP BY a.agent_name, a.office_name
"""

NO_OFFER_SQL = f"""
SELECT p.canonical_property_id, p.address, p.city, p.property_type,
       count(*) AS completed_viewings, p.asking_price
FROM {G}.fact_viewing f
JOIN {G}.dim_property p ON p.property_key = f.property_key
WHERE f.viewing_status = 'Completed'
GROUP BY p.canonical_property_id, p.address, p.city, p.property_type, p.asking_price
HAVING count(*) >= 2 AND count_if(f.offer_made) = 0
ORDER BY completed_viewings DESC, p.canonical_property_id
"""

OFFER_GAP_SQL = f"""
SELECT p.property_type,
       avg(f.offered_price / f.price_at_viewing) * 100 AS offer_pct,
       count(*) AS offers
FROM {G}.fact_viewing f
JOIN {G}.dim_property p ON p.property_key = f.property_key
WHERE f.source_office = 'agency' AND f.offer_made
  AND f.offered_price IS NOT NULL AND f.price_at_viewing > 0
GROUP BY p.property_type
"""

PRICE_M2_SQL = f"""
SELECT property_type, median(asking_price / area_sqm) AS price_m2, count(*) AS properties,
       (SELECT count(*) FROM {G}.dim_property) AS all_properties
FROM {G}.dim_property
WHERE asking_price IS NOT NULL AND area_sqm > 0
GROUP BY property_type
"""


@st.cache_data(ttl=300, show_spinner=False)
def gold_frame(sql, columns):
    # Every row of one gold query as a DataFrame (the API returns text; numbers are converted).
    df = pd.DataFrame(run_query_all(sql) or [], columns=columns)
    for col in df.columns:
        converted = pd.to_numeric(df[col], errors="coerce")
        if converted.notna().sum() == df[col].notna().sum():
            df[col] = converted
    return df


def chart_card(question, show_fn):
    with card(question):
        try:
            with st.spinner("Reading the warehouse (it may need up to a minute to start)..."):
                show_fn()
        except Exception as e:
            st.error(f"This chart could not be loaded ({type(e).__name__}). Try again in a minute.")


def month_label(year, month, last_date):
    # The month of the last viewing is partial unless that day is the month's last day.
    label = MONTHS[month - 1]
    last = pd.Timestamp(last_date)
    if (year, month) == (last.year, last.month) and not last.is_month_end:
        label += f", to {last.day} {MONTHS[month - 1]}"
    return label


def show_monthly():
    df = gold_frame(MONTHLY_SQL, ["year", "month", "office", "viewings", "last_date"])
    df["month_label"] = [month_label(int(y), int(m), d) for y, m, d in zip(df["year"], df["month"], df["last_date"])]
    order = df.sort_values(["year", "month"])["month_label"].drop_duplicates().tolist()
    bars = alt.Chart(df).mark_bar().encode(
        x=alt.X("month_label:N", title="Month", sort=order, axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("office:N", sort=["agency", "franchise"]),
        y=alt.Y("viewings:Q", title="Viewings (count)", axis=alt.Axis(tickMinStep=1)),
        # Agency in the main series and franchise in the second (config.toml order).
        color=alt.Color("office:N", title="Office", scale=alt.Scale(domain=["agency", "franchise"])),
        tooltip=[alt.Tooltip("month_label:N", title="Month"), alt.Tooltip("office:N", title="Office"),
                 alt.Tooltip("viewings:Q", title="Viewings")],
    )
    labels = value_labels(alt.Chart(df), baseline="bottom", dy=-4).encode(
        x=alt.X("month_label:N", sort=order), xOffset=alt.XOffset("office:N", sort=["agency", "franchise"]),
        y="viewings:Q", text="viewings:Q")
    # Independent colour scales: offices on the bars, the theme's text colour on the labels.
    st.altair_chart(chart_layout((bars + labels).resolve_scale(color="independent")))
    st.caption("Completed viewings per month and office. The last month is partial (to the latest viewing). "
               "Live data, including test viewings; report counts use the 23 Nov reference run.")


def offer_rate_text(offers, completed):
    return f"{100 * offers / completed:.1f}%" if completed else ""


def show_offer_rate():
    df = gold_frame(OFFER_RATE_SQL, ["year", "month", "completed", "offers"])
    last = gold_frame(MONTHLY_SQL, ["year", "month", "office", "viewings", "last_date"])["last_date"].max()
    df["month_label"] = [month_label(int(y), int(m), last) for y, m in zip(df["year"], df["month"])]
    # Blank (no bar, no number) for a month with 0 Completed viewings.
    df["rate"] = [100 * o / c if c else None for o, c in zip(df["offers"], df["completed"])]
    df["label"] = [f"{offer_rate_text(o, c)} · {o} of {c}" if c else "" for o, c in zip(df["offers"], df["completed"])]
    order = df["month_label"].tolist()
    best = df.loc[df["rate"].idxmax(), "month_label"] if df["rate"].notna().any() else None
    bars = alt.Chart(df).transform_filter("isValid(datum.rate)").mark_bar().encode(
        x=alt.X("month_label:N", title="Month", sort=order, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("rate:Q", title="Offer rate (%)", scale=alt.Scale(domain=[0, 100])),
        tooltip=[alt.Tooltip("month_label:N", title="Month"), alt.Tooltip("rate:Q", title="Offer rate (%)", format=".1f"),
                 alt.Tooltip("offers:Q", title="Offers"), alt.Tooltip("completed:Q", title="Completed")],
    )
    labels = value_labels(bars, baseline="bottom", dy=-4).encode(text="label:N")
    st.altair_chart(chart_layout(highlight(bars, "month_label", best) + labels))
    st.caption("Offers ÷ viewings, both on Completed viewings only. Bar label: rate · offers of Completed.")


def show_agents():
    df = gold_frame(AGENT_SQL, ["agent", "branch", "viewings", "completed", "offers"])
    df["rate"] = [100 * o / c if c else None for o, c in zip(df["offers"], df["completed"])]
    df = df.sort_values(["rate", "completed", "agent"], ascending=[False, False, True], na_position="last")
    df["Offer rate"] = [offer_rate_text(o, c) for o, c in zip(df["offers"], df["completed"])]
    table = df.rename(columns={"agent": "Agent", "branch": "Branch", "viewings": "Viewings (all)",
                               "completed": "Completed", "offers": "Offers"})
    st.dataframe(table[["Agent", "Offer rate", "Completed", "Offers", "Viewings (all)", "Branch"]],
                 hide_index=True, width="stretch")
    st.caption("Offer rate = offers ÷ Completed viewings; blank when an agent has no Completed viewing.")


def show_no_offer():
    df = gold_frame(NO_OFFER_SQL, ["Property", "Address", "City", "Type", "Completed viewings", "Asking price (BHD)"])
    if df.empty:
        st.info("Every home with 2 or more Completed viewings has had an offer.")
        return
    df = df[["Property", "City", "Completed viewings", "Type", "Asking price (BHD)", "Address"]]
    df["Asking price (BHD)"] = [f"{v:,.0f}" if pd.notna(v) else "" for v in df["Asking price (BHD)"]]
    st.dataframe(df, hide_index=True, width="stretch",
                 column_config={"Property": st.column_config.NumberColumn(format="%d")})
    st.caption("Homes with 2 or more Completed viewings and no offer yet.")


def show_offer_gap():
    df = gold_frame(OFFER_GAP_SQL, ["property_type", "offer_pct", "offers"])
    df = df.sort_values("offer_pct", ascending=False)
    df["label"] = [f"{p:.1f}% · n={n}" for p, n in zip(df["offer_pct"], df["offers"])]
    bars = alt.Chart(df).mark_bar().encode(
        x=alt.X("offer_pct:Q", title="Offer ÷ asking price (%)", scale=alt.Scale(domain=[0, 100])),
        y=alt.Y("property_type:N", title="Property type", sort=df["property_type"].tolist()),
        tooltip=[alt.Tooltip("property_type:N", title="Type"), alt.Tooltip("offer_pct:Q", title="Offer ÷ asking (%)", format=".1f"),
                 alt.Tooltip("offers:Q", title="Offers (n)")],
    )
    labels = value_labels(bars, align="left", dx=4).encode(text="label:N")
    chart = (highlight(bars, "property_type", df["property_type"].iloc[0]) + labels).properties(padding={"right": 90}, height={"step": 36})  # room for the labels
    st.altair_chart(chart_layout(chart))
    st.caption("Average offered price ÷ asking price at the viewing. Agency only: offered_price is recorded "
               "by the agency office only. n = number of offers.")


def show_price_m2():
    df = gold_frame(PRICE_M2_SQL, ["property_type", "price_m2", "properties", "all_properties"])
    df = df.sort_values("price_m2", ascending=False)
    df["label"] = [f"BHD {v:,.0f} · n={n}" for v, n in zip(df["price_m2"], df["properties"])]
    bars = alt.Chart(df).mark_bar().encode(
        x=alt.X("price_m2:Q", title="Price per m² (BHD)"),
        y=alt.Y("property_type:N", title="Property type", sort=df["property_type"].tolist()),
        tooltip=[alt.Tooltip("property_type:N", title="Type"), alt.Tooltip("price_m2:Q", title="Median BHD per m²", format=",.0f"),
                 alt.Tooltip("properties:Q", title="Properties (n)")],
    )
    labels = value_labels(bars, align="left", dx=4).encode(text="label:N")
    chart = (highlight(bars, "property_type", df["property_type"].iloc[0]) + labels).properties(padding={"right": 90}, height={"step": 36})  # room for the labels
    st.altair_chart(chart_layout(chart))
    priced, total = int(df["properties"].sum()), int(df["all_properties"].iloc[0])
    st.caption(f"Median asking price ÷ area. {priced} of {total} properties have price and area.")


st.divider()
left, right = st.columns(2)
with left:
    chart_card("Are viewings growing each month?", show_monthly)
with right:
    chart_card("How many viewings end in an offer?", show_offer_rate)
left, right = st.columns(2)
with left:
    chart_card("Which agents convert best?", show_agents)
with right:
    chart_card("Which homes get viewed but no offer?", show_no_offer)
left, right = st.columns(2)
with left:
    chart_card("How close do offers get to the asking price?", show_offer_gap)
with right:
    chart_card("What does a m² cost?", show_price_m2)