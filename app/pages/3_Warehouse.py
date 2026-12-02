import math
import sys
import time
from pathlib import Path
import requests
import streamlit as st
import pandas as pd
import altair as alt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/, where the shared ui.py lives
from ui import (SERIES_ROLES, apply_theme, big_number, card, chart_layout, chip, count_label,  # noqa: E402
                highlight, insight, kpi_card, page_header, rows_highlighted, source, value_labels)

st.set_page_config(layout="wide", page_title="Warehouse")
apply_theme()

page_header("For office managers · Warehouse", "How are viewings going?")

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


def last_run_label(value):
    # The statements API returns the time as text, e.g. "2026-11-30T22:04:48.610Z".
    try:
        return f"Last run {pd.Timestamp(value):%d %b %H:%M} UTC"
    except (TypeError, ValueError):
        return "Last run unknown"


with st.spinner("Reading last run time (the warehouse may need to wake up)..."):
    before = run_query(COUNTS_SQL)

if "running" not in st.session_state:
    st.session_state.running = False
if "result" not in st.session_state:
    st.session_state.result = None


def on_sync_click():
    """Button callback: sets the running flag, which greys out the Sync now
    button so a second run cannot be started during a run."""
    st.session_state.running = True


# Header row: Sync now (the main button) and the time of the last run, then what the data includes.
with st.container(horizontal=True, vertical_alignment="center"):
    st.button("Sync now", type="primary", disabled=st.session_state.running, on_click=on_sync_click)
    chip(last_run_label(before[3]))
st.caption("Live data, including test viewings; the report counts use the 23 Nov reference run.")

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
    if is_partial(year, month, last_date):
        label += f", to {pd.Timestamp(last_date).day} {MONTHS[month - 1]}"
    return label


def is_partial(year, month, last_date):
    last = pd.Timestamp(last_date)
    return (year, month) == (last.year, last.month) and not last.is_month_end


def offer_rate_text(offers, completed):
    return f"{100 * offers / completed:.1f}%" if completed else ""


NO_OFFER_COLUMNS = ["Property", "Address", "City", "Type", "Completed viewings", "Asking price (BHD)"]
RATE_COLUMNS = ["year", "month", "completed", "offers"]
MONTHLY_COLUMNS = ["year", "month", "office", "viewings", "last_date"]


def show_kpis():
    # The key numbers, from the same cached queries as the charts below.
    try:
        with st.spinner("Reading the warehouse (it may need up to a minute to start)..."):
            rates = gold_frame(OFFER_RATE_SQL, RATE_COLUMNS)
            follow_up = gold_frame(NO_OFFER_SQL, NO_OFFER_COLUMNS)
    except Exception as e:
        st.error(f"The key numbers could not be loaded ({type(e).__name__}). Try again in a minute.")
        return
    completed, offers = int(rates["completed"].sum()), int(rates["offers"].sum())
    columns = st.columns(4)
    with columns[0]:
        kpi_card("Completed viewings", f"{completed}", "both offices")
    with columns[1]:
        kpi_card("Offers", f"{offers}", "made at a Completed viewing")
    with columns[2]:
        kpi_card("Offer rate", offer_rate_text(offers, completed) or "—",
                 f"{offers} of {completed} Completed viewings", accent=True)
    with columns[3]:
        kpi_card("Homes to follow up", f"{len(follow_up)}", "2 or more Completed viewings, no offer", feature=True)


def show_offices():
    # Sama's viewings-by-office chart: the same query and the same office filter, restyled.
    choice = st.segmented_control("Office", ["combined", "agency", "franchise"], default="combined",
                                  required=True, key="office_filter")
    rows = run_query_all(OFFICE_SQL)
    data = [{"office": r[0], "viewings": int(r[1]), "offers": int(r[2])} for r in rows]
    if choice != "combined":
        data = [d for d in data if d["office"] == choice]
    df = pd.DataFrame(data).set_index("office")
    plot = df.reset_index()
    offices = ["agency", "franchise"]
    bars = alt.Chart(plot).mark_bar().encode(
        x=alt.X("office:N", title="Office", sort=offices, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("viewings:Q", title="Viewings (count, all statuses)", axis=alt.Axis(tickMinStep=1)),
        # Agency in the main series and franchise in the second (config.toml order).
        color=alt.Color("office:N", legend=None, scale=alt.Scale(domain=offices)),
        tooltip=[alt.Tooltip("office:N", title="Office"), alt.Tooltip("viewings:Q", title="Viewings"),
                 alt.Tooltip("offers:Q", title="Offers")],
    )
    labels = value_labels(alt.Chart(plot), baseline="bottom", dy=-4).encode(
        x=alt.X("office:N", sort=offices), y="viewings:Q", text="viewings:Q")
    chart = (bars + labels).resolve_scale(color="independent").properties(height=240)
    st.altair_chart(chart_layout(chart))
    st.table(df)
    if len(plot) > 1:
        top = plot.sort_values("viewings", ascending=False).iloc[0]
        other = plot[plot["office"] != top["office"]].iloc[0]
        insight(f"**{top['office'].capitalize()}** has {int(top['viewings'])} viewings, "
                f"{other['office']} {int(other['viewings'])}; {count_label(int(plot['offers'].sum()), 'offer')} in all.")
    elif len(plot) == 1:
        insight(f"**{plot['office'].iloc[0].capitalize()}**: {int(plot['viewings'].iloc[0])} viewings and "
                f"{count_label(int(plot['offers'].iloc[0]), 'offer')}.")
    source("gold.fact_viewing and dim_office (Databricks), all statuses.")


def partial_bars(chart, colour_field, domain):
    # A partial month gets a light fill with a full-colour outline, so it still reads as a bar.
    return chart.encode(
        fillOpacity=alt.condition("datum.partial", alt.value(0.3), alt.value(1)),
        stroke=alt.Stroke(f"{colour_field}:N", scale=alt.Scale(domain=list(domain)), legend=None),
    )


def show_monthly():
    df = gold_frame(MONTHLY_SQL, MONTHLY_COLUMNS)
    df["month_label"] = [month_label(int(y), int(m), d) for y, m, d in zip(df["year"], df["month"], df["last_date"])]
    df["partial"] = [is_partial(int(y), int(m), d) for y, m, d in zip(df["year"], df["month"], df["last_date"])]
    order = df.sort_values(["year", "month"])["month_label"].drop_duplicates().tolist()
    offices = ["agency", "franchise"]
    bars = partial_bars(alt.Chart(df).mark_bar(strokeWidth=1.5).encode(
        x=alt.X("month_label:N", title="Month", sort=order, axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("office:N", sort=offices),
        y=alt.Y("viewings:Q", title="Viewings (count)", axis=alt.Axis(tickMinStep=1)),
        # Agency in the main series and franchise in the second (config.toml order).
        color=alt.Color("office:N", title="Office", scale=alt.Scale(domain=offices)),
        tooltip=[alt.Tooltip("month_label:N", title="Month"), alt.Tooltip("office:N", title="Office"),
                 alt.Tooltip("viewings:Q", title="Viewings")],
    ), "office", offices)
    labels = value_labels(alt.Chart(df), baseline="bottom", dy=-4).encode(
        x=alt.X("month_label:N", sort=order), xOffset=alt.XOffset("office:N", sort=offices),
        y="viewings:Q", text="viewings:Q")
    # Independent colour scales: offices on the bars, the theme's text colour on the labels.
    st.altair_chart(chart_layout((bars + labels).resolve_scale(color="independent")))
    totals = df.groupby(["year", "month"], sort=True).agg(viewings=("viewings", "sum"),
                                                           partial=("partial", "first")).reset_index()
    full = totals[~totals["partial"]]
    peak = totals.loc[totals["viewings"].idxmax()]
    rising = len(full) > 1 and full["viewings"].is_monotonic_increasing and int(peak["month"]) == int(full["month"].iloc[-1])
    text = (f"Viewings rose every month to **{int(peak['viewings'])} in {MONTHS[int(peak['month']) - 1]}**" if rising
            else f"The busiest month was **{MONTHS[int(peak['month']) - 1]} ({int(peak['viewings'])} viewings)**")
    last = totals.iloc[-1]
    if bool(last["partial"]):
        day = pd.Timestamp(df["last_date"].max()).day
        text += f"; {MONTHS[int(last['month']) - 1]} has {int(last['viewings'])} so far (to {day} {MONTHS[int(last['month']) - 1]})"
    insight(text + ".")
    source("gold.fact_viewing, dim_date and dim_office (Databricks), Completed viewings. "
           "The partial month has a light fill.")


def show_offer_rate():
    df = gold_frame(OFFER_RATE_SQL, RATE_COLUMNS)
    last = gold_frame(MONTHLY_SQL, MONTHLY_COLUMNS)["last_date"].max()
    df["month_label"] = [month_label(int(y), int(m), last) for y, m in zip(df["year"], df["month"])]
    df["partial"] = [is_partial(int(y), int(m), last) for y, m in zip(df["year"], df["month"])]
    # Blank (no bar, no number) for a month with 0 Completed viewings.
    df["rate"] = [100 * o / c if c else None for o, c in zip(df["offers"], df["completed"])]
    df["label"] = [f"{offer_rate_text(o, c)} · {o} of {c}" if c else "" for o, c in zip(df["offers"], df["completed"])]
    order = df["month_label"].tolist()
    rated = df[df["rate"].notna()]
    latest = rated["month_label"].iloc[-1] if len(rated) else None
    bars = alt.Chart(df).transform_filter("isValid(datum.rate)").mark_bar(strokeWidth=1.5).encode(
        x=alt.X("month_label:N", title="Month", sort=order, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("rate:Q", title="Offer rate (%)", scale=alt.Scale(domain=[0, 100])),
        tooltip=[alt.Tooltip("month_label:N", title="Month"), alt.Tooltip("rate:Q", title="Offer rate (%)", format=".1f"),
                 alt.Tooltip("offers:Q", title="Offers"), alt.Tooltip("completed:Q", title="Completed")],
    )
    # The latest month is the one highlighted item: the story is how the rate is moving.
    bars = partial_bars(highlight(bars, "month_label", latest), "_bar_role", SERIES_ROLES)
    labels = value_labels(alt.Chart(df).transform_filter("isValid(datum.rate)"), baseline="bottom", dy=-4).encode(
        x=alt.X("month_label:N", sort=order), y="rate:Q", text="label:N")
    st.altair_chart(chart_layout(bars + labels))
    if len(rated) > 1:
        first, end = rated.iloc[0], rated.iloc[-1]
        falling = rated["rate"].is_monotonic_decreasing and rated["rate"].nunique() == len(rated)
        name = lambda r: MONTHS[int(r["month"]) - 1]  # noqa: E731
        if falling:
            insight(f"The offer rate has fallen every month, from **{offer_rate_text(first['offers'], first['completed'])} "
                    f"in {name(first)}** to **{offer_rate_text(end['offers'], end['completed'])} in {name(end)}**"
                    f"{' (a partial month)' if bool(end['partial']) else ''}.")
        else:
            best = rated.loc[rated["rate"].idxmax()]
            insight(f"Best month: **{name(best)} ({offer_rate_text(best['offers'], best['completed'])})**; "
                    f"latest: {name(end)} ({offer_rate_text(end['offers'], end['completed'])}).")
    source("gold.fact_viewing and dim_date (Databricks). Offers ÷ viewings, both on Completed viewings only. "
           "Bar label: rate · offers of Completed.")


def show_agents():
    df = gold_frame(AGENT_SQL, ["agent", "branch", "viewings", "completed", "offers"])
    df["rate"] = [100 * o / c if c else None for o, c in zip(df["offers"], df["completed"])]
    # Volume first: a rate from 1 or 2 viewings says little, so the busiest agents lead.
    df = df.sort_values(["completed", "offers", "agent"], ascending=[False, False, True])
    table = df.rename(columns={"agent": "Agent", "branch": "Branch", "viewings": "Viewings (all)",
                               "completed": "Completed", "offers": "Offers", "rate": "Offer rate"})
    st.dataframe(table[["Agent", "Completed", "Offers", "Offer rate", "Viewings (all)", "Branch"]],
                 hide_index=True, width="stretch",
                 column_config={"Offer rate": st.column_config.ProgressColumn(
                     "Offer rate", format="%.1f%%", min_value=0, max_value=100, color="gray")})
    top = df.iloc[0]
    text = (f"**{top['agent']}** has the most Completed viewings ({int(top['completed'])}, "
            f"{count_label(int(top['offers']), 'offer')}).")
    if (df["completed"] <= 2).sum() > len(df) / 2:
        text += " Most agents have 2 or fewer, so read each rate with its count."
    insight(text)
    source("gold.fact_viewing and dim_agent (Databricks). Offer rate = offers ÷ Completed viewings; "
           "blank when an agent has no Completed viewing.")


def show_no_offer():
    df = gold_frame(NO_OFFER_SQL, NO_OFFER_COLUMNS)
    if df.empty:
        st.info("Every home with 2 or more Completed viewings has had an offer.")
        return
    rows_highlighted(
        ((f"{int(r['Property'])} · {r['City']}",
          f"{r['Type']} · {r['Completed viewings']} Completed viewings, no offer · "
          + (f"BHD {r['Asking price (BHD)']:,.0f}" if pd.notna(r["Asking price (BHD)"]) else "no price"))
         for _, r in df.iterrows()),
        "Homes that need a follow-up")
    insight(f"**{count_label(len(df), 'home')}** had 2 or more Completed viewings and no offer yet.")
    source("gold.fact_viewing and dim_property (Databricks).")


def show_offer_gap():
    df = gold_frame(OFFER_GAP_SQL, ["property_type", "offer_pct", "offers"])
    if df.empty:
        st.info("No agency offers with a price yet.")
        return
    df = df.sort_values("offer_pct", ascending=False)
    total = int(df["offers"].sum())
    overall = float((df["offer_pct"] * df["offers"]).sum() / total)  # the mean over every offer
    big_number(f"{overall:.1f}%", f"of the asking price on average, over {count_label(total, 'agency offer')}")
    insight(" · ".join(f"{t} {p:.1f}% ({n})" for t, p, n in zip(df["property_type"], df["offer_pct"], df["offers"]))
            + f". On average, every type is within **{math.ceil(100 - float(df['offer_pct'].min()))}%** of the asking price.")
    source("gold.fact_viewing and dim_property (Databricks). Offered price ÷ asking price at the viewing; "
           "agency only, as offered_price is recorded by the agency office only. In brackets: offers.")


def show_price_m2():
    df = gold_frame(PRICE_M2_SQL, ["property_type", "price_m2", "properties", "all_properties"])
    df = df.sort_values("price_m2", ascending=False)
    df["label"] = [f"BHD {v:,.0f} · n={n}" for v, n in zip(df["price_m2"], df["properties"])]
    top = df.iloc[0]
    bars = alt.Chart(df).mark_bar().encode(
        x=alt.X("price_m2:Q", title="Price per m² (BHD)"),
        y=alt.Y("property_type:N", title="Property type", sort=df["property_type"].tolist()),
        tooltip=[alt.Tooltip("property_type:N", title="Type"), alt.Tooltip("price_m2:Q", title="Median BHD per m²", format=",.0f"),
                 alt.Tooltip("properties:Q", title="Properties (n)")],
    )
    labels = value_labels(bars, align="left", dx=4).encode(text="label:N")
    chart = (highlight(bars, "property_type", top["property_type"]) + labels).properties(padding={"right": 90}, height={"step": 40})  # room for the labels
    st.altair_chart(chart_layout(chart))
    priced, total = int(df["properties"].sum()), int(df["all_properties"].iloc[0])
    text = f"**{top['property_type']}** costs the most per m² (BHD {top['price_m2']:,.0f})"
    if int(top["properties"]) == 1 and len(df) > 1:
        text += f", from one home; next is {df['property_type'].iloc[1]} (BHD {df['price_m2'].iloc[1]:,.0f})"
    insight(text + f". {priced} of {total} properties have price and area.")
    source("gold.dim_property (Databricks). Median asking price ÷ area.")


show_kpis()
left, right = st.columns(2)
with left:
    with card("What is in the pipeline now?"):
        st.table({"": LABELS, "Now": before})
        source("bronze, staging and gold row counts (Databricks), read when the page opens.")
with right:
    chart_card("How many viewings does each office have?", show_offices)
left, right = st.columns(2)
with left:
    chart_card("Are viewings growing each month?", show_monthly)
with right:
    chart_card("How many viewings end in an offer?", show_offer_rate)
left, right = st.columns(2)
with left:
    chart_card("Which homes need a follow-up?", show_no_offer)
with right:
    chart_card("Which agents convert best?", show_agents)
left, right = st.columns(2)
with left:
    chart_card("What does a m² cost?", show_price_m2)
with right:
    chart_card("How close do offers get to the asking price?", show_offer_gap)
