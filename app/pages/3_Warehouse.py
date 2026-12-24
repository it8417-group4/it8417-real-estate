import sys
import time
from pathlib import Path
import requests
import streamlit as st
import pandas as pd
import altair as alt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/, where the shared ui.py lives
from ui import (SERIES_ROLES, STORY_HOME, apply_theme, card, chart_layout, chip, count_label,  # noqa: E402
                highlight, insight, next_page, page_header, rows_highlighted, series, source, stat_strip, story, story_on, value_labels)
from visuals import office_funnel, sync_counts  # noqa: E402

st.set_page_config(layout="wide", page_icon=":material/window:", page_title="Warehouse")
apply_theme()

page_header("For office managers", "How are viewings going?",
            "Both offices together, from the star schema in Databricks. Live data, including test viewings; the "
            "report counts use the 23 Nov reference run.")
story_place = story(4, "The two clean records are now one home. What does the manager learn from its viewings?")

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


def run_query_all(sql):
    """Same call as run_query, but returns every result row.
    Used for the gold charts below."""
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


# --- Charts for website users (gold) -------------------------------------------------------
# Each chart reads gold through the same statements API (run_query_all), cached for 5 minutes,
# and shows its own error message, so the rest of the page loads while the warehouse starts.
# Offer rate = offers / viewings, both counted on Completed viewings only; blank for 0 Completed.

G = "real_estate.gold"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Query B: Completed viewings and offers per week (weeks start on Monday) and office, with the
# date of the last viewing (read-only). Home uses the same query for its sparkline.
WEEKLY_SQL = f"""
SELECT CAST(date_trunc('WEEK', d.full_date) AS DATE) AS week_start, o.office_name AS office,
       count(*) AS completed, count_if(f.offer_made) AS offers,
       (SELECT max(d2.full_date) FROM {G}.fact_viewing f2
        JOIN {G}.dim_date d2 ON d2.date_key = f2.date_key) AS last_date
FROM {G}.fact_viewing f
JOIN {G}.dim_date d ON d.date_key = f.date_key
JOIN {G}.dim_office o ON o.office_key = f.office_key
WHERE f.viewing_status = 'Completed'
GROUP BY CAST(date_trunc('WEEK', d.full_date) AS DATE), o.office_name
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

# Viewings booked, completed and with an offer per office, for the back-to-back funnel (read-only).
FUNNEL_SQL = f"""
SELECT o.office_name AS office, count(*) AS booked,
       count_if(f.viewing_status = 'Completed') AS completed,
       count_if(f.viewing_status = 'Completed' AND f.offer_made) AS offers
FROM {G}.fact_viewing f
JOIN {G}.dim_office o ON o.office_key = f.office_key
GROUP BY o.office_name
ORDER BY o.office_name
"""

# The home of the story against all homes: Completed viewings and offers (read-only).
STORY_SQL = f"""
SELECT count_if(p.canonical_property_id = {STORY_HOME}) AS viewings,
       count_if(p.canonical_property_id = {STORY_HOME} AND f.offer_made) AS offers,
       count(*) AS all_viewings, count_if(f.offer_made) AS all_offers
FROM {G}.fact_viewing f
JOIN {G}.dim_property p ON p.property_key = f.property_key
WHERE f.viewing_status = 'Completed'
"""

# Completed viewings per weekday and month, for the heatmap (read-only).
WEEKDAY_MONTH_SQL = f"""
SELECT d.year, d.month, d.weekday_name, count(*) AS completed
FROM {G}.fact_viewing f
JOIN {G}.dim_date d ON d.date_key = f.date_key
WHERE f.viewing_status = 'Completed'
GROUP BY d.year, d.month, d.weekday_name
"""

# Every agency offer with its price, for the dots (read-only); the averages below come from OFFER_GAP_SQL.
OFFERS_SQL = f"""
SELECT p.canonical_property_id, p.city, p.property_type, f.offered_price, f.price_at_viewing
FROM {G}.fact_viewing f
JOIN {G}.dim_property p ON p.property_key = f.property_key
WHERE f.source_office = 'agency' AND f.offer_made
  AND f.offered_price IS NOT NULL AND f.price_at_viewing > 0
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

# Query A: one row per home with an asking price and an area (read-only). Home uses the same
# query for its "space for the money" scatter.
HOMES_SQL = f"""
SELECT canonical_property_id, address, city, property_type, bedrooms, area_sqm, asking_price
FROM {G}.dim_property
WHERE asking_price IS NOT NULL AND area_sqm > 0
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
WEEKLY_COLUMNS = ["week_start", "office", "completed", "offers", "last_date"]
HOMES_COLUMNS = ["property_id", "address", "city", "type", "bedrooms", "area", "price"]
OFFICES = ["agency", "franchise"]  # agency in the main series, franchise in the second (config.toml order)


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
    stat_strip([
        {"label": "Completed viewings", "value": completed, "note": "both offices"},
        {"label": "Offers", "value": offers, "note": "made at a Completed viewing"},
        {"label": "Offer rate", "value": offer_rate_text(offers, completed) or "—", "hot": True,
         "note": f"{offers} of {completed} Completed viewings"},
        {"label": "Homes to follow up", "value": len(follow_up), "note": "2 or more Completed viewings, no offer"},
    ])


def show_story():
    # The home of the story in numbers: its Completed viewings and offers against every home.
    if not story_on():
        return
    try:
        df = gold_frame(STORY_SQL, ["viewings", "offers", "all_viewings", "all_offers"])
        viewings, offers, all_viewings, all_offers = (int(v) for v in df.iloc[0])
    except Exception:
        return  # the charts below already say that the warehouse cannot be read
    if not viewings:
        story(4, f"Home {STORY_HOME} has no completed viewing in the warehouse at the moment, so its story stops here.", story_place)
        return
    story(4, f"The manager sees {count_label(viewings, 'completed viewing')} and {count_label(offers, 'offer')} for this home: "
             f"{offers} in {viewings}, against {all_offers} in {all_viewings} for all homes.", story_place)


def show_funnel():
    df = gold_frame(FUNNEL_SQL, ["office", "booked", "completed", "offers"])
    st.altair_chart(chart_layout(office_funnel(df)))
    df["rate"] = [100 * o / c if c else 0.0 for o, c in zip(df["offers"], df["completed"])]
    best, other = df.loc[df["rate"].idxmax()], df.loc[df["rate"].idxmin()]
    insight(f"**The {best['office']}**: {best['rate']:.1f}% of its Completed viewings end in an offer, against "
            f"{other['rate']:.1f}% at the {other['office']}. Both complete almost the same number of viewings.")
    source("gold.fact_viewing and dim_office (Databricks). Booked = every viewing, including scheduled and "
           "cancelled ones. In brackets: offers ÷ completed viewings.")


WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def show_heatmap():
    df = gold_frame(WEEKDAY_MONTH_SQL, ["year", "month", "weekday", "completed"])
    last = gold_frame(WEEKLY_SQL, WEEKLY_COLUMNS)["last_date"].max()
    months = df[["year", "month"]].drop_duplicates().sort_values(["year", "month"])
    grid = months.merge(pd.DataFrame({"weekday": WEEKDAYS}), how="cross")  # a day with none is 0
    df = grid.merge(df, how="left").fillna({"completed": 0}).astype({"completed": int})
    df["month_label"] = [month_label(int(y), int(m), last) for y, m in zip(df["year"], df["month"])]
    order = list(dict.fromkeys(df["month_label"]))
    top = df.loc[df["completed"].idxmax()]
    df["peak"] = (df["weekday"] == top["weekday"]) & (df["month_label"] == top["month_label"])
    x = alt.X("weekday:N", title="Weekday", sort=WEEKDAYS,
              axis=alt.Axis(labelAngle=0, orient="top", labelExpr="slice(datum.label, 0, 3)"))
    y = alt.Y("month_label:N", title="Month", sort=order)
    scale = {"x": alt.X("weekday:N", sort=WEEKDAYS), "y": alt.Y("month_label:N", sort=order)}
    cells = alt.Chart(df).mark_rect(cornerRadius=2).encode(
        x=x.scale(padding=0.06), y=y.scale(padding=0.06),
        color=alt.Color("completed:Q", title="Completed (count)", scale=alt.Scale(domainMin=0),
                        legend=alt.Legend(gradientLength=140, tickCount=3)),
        tooltip=[alt.Tooltip("weekday:N", title="Weekday"), alt.Tooltip("month_label:N", title="Month"),
                 alt.Tooltip("completed:Q", title="Completed viewings")])
    peak = df[df["peak"]]
    lit = series(alt.Chart(peak).mark_rect(cornerRadius=2).encode(**scale), "accent")
    numbers = value_labels(alt.Chart(df[~df["peak"]]), fontSize=13).encode(text="completed:Q", **scale)
    peak_number = series(alt.Chart(peak).mark_text(fontSize=14, fontWeight=600).encode(text="completed:Q", **scale), "on accent")
    chart = (cells + lit + numbers + peak_number).resolve_scale(color="independent").properties(height=330)
    st.altair_chart(chart_layout(chart))
    by_day = df.groupby("weekday")["completed"].sum()
    insight(f"**{top['weekday']}s in {pd.Timestamp(int(top['year']), int(top['month']), 1):%B}** were the busiest ({int(top['completed'])} viewings). "
            f"Over all months, {by_day.idxmax()} leads with {int(by_day.max())} and {by_day.idxmin()} has the fewest ({int(by_day.min())}).")
    source("gold.fact_viewing and dim_date (Databricks), Completed viewings.")


def day_month(value):
    # "26 Oct": the day without a leading zero, on every platform.
    value = pd.Timestamp(value)
    return f"{value.day} {value:%b}"


def weekly_frame():
    # Query B with every week from the first to the week of the last viewing, for both offices
    # (a week with no Completed viewing is 0). partial marks the last week when the data stops
    # before its Sunday.
    df = gold_frame(WEEKLY_SQL, WEEKLY_COLUMNS)
    if df.empty:
        return df, None
    last = pd.Timestamp(df["last_date"].max())
    df["week_start"] = pd.to_datetime(df["week_start"])
    weeks = pd.date_range(df["week_start"].min(), last - pd.Timedelta(days=last.weekday()), freq="W-MON")
    grid = pd.MultiIndex.from_product([weeks, OFFICES], names=["week_start", "office"])
    df = (df.set_index(["week_start", "office"])[["completed", "offers"]]
          .reindex(grid, fill_value=0).astype(int).reset_index())
    df["week"] = [day_month(w) for w in df["week_start"]]
    df["partial"] = df["week_start"] + pd.Timedelta(days=6) > last
    return df, last


def weekly_insight(df, totals, peak, offices):
    # Peak week, then each office's range since: "Slowing down" when every week after the peak
    # is below the median of the weeks before it.
    before = totals[totals["week_start"] < peak["week_start"]]["completed"]
    after = totals[totals["week_start"] > peak["week_start"]]
    who = "viewings" if len(offices) > 1 else f"{offices[0]} viewings"
    text = (f"{who} peaked in the **week of {day_month(peak['week_start'])}** ({int(peak['completed'])} Completed, "
            f"{count_label(int(peak['offers']), 'offer')})")
    if len(after) and len(before) and (after["completed"] < before.median()).all():
        text = "**Slowing down**: " + text
    else:
        text = text[0].upper() + text[1:]
    ranges = []
    for office in offices:
        since = df[(df["office"] == office) & (df["week_start"] > peak["week_start"])]["completed"]
        if since.empty:
            continue
        low, high = int(since.min()), int(since.max())
        ranges.append(f"{office} none" if high == 0 else f"{office} {low} a week" if low == high
                      else f"{office} {low}–{high} a week")
    if ranges:
        text += f". Since the week of {day_month(after['week_start'].iloc[0])}: " + ", ".join(ranges)
    return text + "."


def show_weekly():
    # Sama's office filter, now on the weekly line: both offices, or one of them.
    choice = st.segmented_control("Office", ["combined", "agency", "franchise"], default="combined",
                                  required=True, key="office_filter")
    df, last = weekly_frame()
    if df.empty:
        st.info("No Completed viewings yet.")
        return
    offices = OFFICES if choice == "combined" else [choice]
    df = df[df["office"].isin(offices)]
    order = df.drop_duplicates("week_start")["week"].tolist()
    totals = df.groupby("week_start", as_index=False)[["completed", "offers"]].sum()
    peak = totals.loc[totals["completed"].idxmax()]
    peak_week = day_month(peak["week_start"])
    x = alt.X("week:O", title="Week (starting Monday)", sort=order,
              axis=alt.Axis(labelAngle=0, labelOverlap="parity"))
    # Two counts of headroom above the highest dot, so the peak label sits clear of the lines.
    y_scale = alt.Scale(domainMax=int(df["completed"].max()) + 2)
    lines = alt.Chart(df).mark_line(strokeWidth=2).encode(
        x=x, y=alt.Y("completed:Q", title="Completed (count)", scale=y_scale, axis=alt.Axis(tickMinStep=1)),
        # Both offices stay in the scale, so each keeps its colour; the legend lists the ones shown.
        color=alt.Color("office:N", title="Office", scale=alt.Scale(domain=OFFICES),
                        legend=alt.Legend(values=offices, description="Office: " + ", ".join(offices))))
    # A dot per week; the partial last week is a hollow dot.
    dots = alt.Chart(df).mark_point(filled=True, size=45, strokeWidth=1.5).encode(
        x=x, y="completed:Q",
        color=alt.Color("office:N", scale=alt.Scale(domain=OFFICES), legend=None),
        stroke=alt.Stroke("office:N", scale=alt.Scale(domain=OFFICES), legend=None),
        fillOpacity=alt.condition("datum.partial", alt.value(0), alt.value(1)),
        tooltip=[alt.Tooltip("week:N", title="Week starting"), alt.Tooltip("office:N", title="Office"),
                 alt.Tooltip("completed:Q", title="Completed"), alt.Tooltip("offers:Q", title="Offers")])
    # The peak week is the one highlighted item: an amber dashed line with its numbers.
    marker = alt.Chart(pd.DataFrame({"week": [peak_week]}))
    rule = series(marker.mark_rule(strokeDash=[4, 3], strokeWidth=2).encode(x=alt.X("week:O", sort=order)), "accent")
    left_half = order.index(peak_week) < len(order) / 2
    rule_label = value_labels(marker, align="left" if left_half else "right", baseline="top",
                              dx=6 if left_half else -6).encode(
        x=alt.X("week:O", sort=order), y=alt.value(4),
        text=alt.value(f"Peak: {int(peak['completed'])} Completed, {count_label(int(peak['offers']), 'offer')}"))
    chart = (lines + dots + rule + rule_label).resolve_scale(color="independent").properties(height=340)
    st.altair_chart(chart_layout(chart))
    # Each office's totals under the chart, as narrow as the numbers, so it fits at any width.
    table = (df.groupby("office", sort=False)[["completed", "offers"]].sum()
             .rename(columns={"completed": "Completed", "offers": "Offers"}))
    table["Offer rate"] = [offer_rate_text(o, c) or "—" for o, c in zip(table["Offers"], table["Completed"])]
    st.table(table.rename_axis("Office"), width="content")
    insight(weekly_insight(df, totals, peak, offices))
    note = f" The last week has data to {day_month(last)} only (hollow dot)." if df["partial"].any() else ""
    source("gold.fact_viewing, dim_date and dim_office (Databricks), Completed viewings per week; weeks start "
           f"on Monday. Dashed line: the peak week.{note}")


def partial_bars(chart, colour_field, domain):
    # A partial month gets a light fill with a full-colour outline, so it still reads as a bar.
    return chart.encode(
        fillOpacity=alt.condition("datum.partial", alt.value(0.3), alt.value(1)),
        stroke=alt.Stroke(f"{colour_field}:N", scale=alt.Scale(domain=list(domain)), legend=None),
    )


def show_offer_rate():
    df = gold_frame(OFFER_RATE_SQL, RATE_COLUMNS)
    last = gold_frame(WEEKLY_SQL, WEEKLY_COLUMNS)["last_date"].max()
    df["month_label"] = [month_label(int(y), int(m), last) for y, m in zip(df["year"], df["month"])]
    df["partial"] = [is_partial(int(y), int(m), last) for y, m in zip(df["year"], df["month"])]
    # Blank (no bar, no number) for a month with 0 Completed viewings.
    df["rate"] = [100 * o / c if c else None for o, c in zip(df["offers"], df["completed"])]
    df["label"] = [offer_rate_text(o, c) if c else "" for o, c in zip(df["offers"], df["completed"])]
    df["share"] = [f"{o} of {c}" if c else "" for o, c in zip(df["offers"], df["completed"])]
    order = df["month_label"].tolist()
    rated = df[df["rate"].notna()]
    latest = rated["month_label"].iloc[-1] if len(rated) else None
    bars = alt.Chart(df).transform_filter("isValid(datum.rate)").mark_bar(strokeWidth=1.5).encode(
        x=alt.X("month_label:N", title="Month", sort=order, axis=alt.Axis(labelAngle=0, labelExpr="split(datum.label, ', ')")),
        y=alt.Y("rate:Q", title="Offer rate (%)", scale=alt.Scale(domain=[0, 105], nice=False), axis=alt.Axis(values=[0, 25, 50, 75, 100])),
        tooltip=[alt.Tooltip("month_label:N", title="Month"), alt.Tooltip("rate:Q", title="Offer rate (%)", format=".1f"),
                 alt.Tooltip("offers:Q", title="Offers"), alt.Tooltip("completed:Q", title="Completed")],
    )
    # The latest month is the one highlighted item: the story is how the rate is moving.
    bars = partial_bars(highlight(bars, "month_label", latest), "_bar_role", SERIES_ROLES)
    # Two short lines above each bar: the rate, then the offers and viewings behind it.
    text = alt.Chart(df).transform_filter("isValid(datum.rate)")
    at = {"x": alt.X("month_label:N", sort=order), "y": "rate:Q"}
    labels = (value_labels(text, baseline="bottom", dy=-19, fontWeight=600).encode(text="label:N", **at)
              + value_labels(text, baseline="bottom", dy=-4, fontSize=11).encode(text="share:N", **at))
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
           "Under each rate: offers of Completed viewings.")


def show_agents():
    df = gold_frame(AGENT_SQL, ["agent", "branch", "viewings", "completed", "offers"])
    df["rate"] = [100 * o / c if c else None for o, c in zip(df["offers"], df["completed"])]
    # Volume first: a rate from 1 or 2 viewings says little, so the busiest agents lead.
    df = df.sort_values(["completed", "offers", "agent"], ascending=[False, False, True])
    table = df.rename(columns={"agent": "Agent", "branch": "Branch", "viewings": "Viewings (all)",
                               "completed": "Completed", "offers": "Offers", "rate": "Offer rate"})
    # Five columns (no "Viewings (all)"), so the table fits its card at 1366–1536 px.
    st.dataframe(table[["Agent", "Completed", "Offers", "Offer rate", "Branch"]],
                 hide_index=True, width="stretch",
                 # Widths in px add up to the card at 1366 px (451 of 455), so no column is cut off.
                 column_config={"Agent": st.column_config.TextColumn(width=115),
                                "Completed": st.column_config.NumberColumn(width=80),
                                "Offers": st.column_config.NumberColumn(width=56),
                                "Offer rate": st.column_config.ProgressColumn(
                                    "Offer rate", format="%.1f%%", min_value=0, max_value=100, color="gray",
                                    width=96),
                                "Branch": st.column_config.TextColumn(width=104)})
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
    gap = gold_frame(OFFER_GAP_SQL, ["property_type", "offer_pct", "offers"])
    if gap.empty:
        st.info("No agency offers with a price yet.")
        return
    total = int(gap["offers"].sum())
    overall = float((gap["offer_pct"] * gap["offers"]).sum() / total)  # the mean over every offer
    df = gold_frame(OFFERS_SQL, ["property_id", "city", "type", "offered", "asked"])
    df["pct"] = 100 * df["offered"] / df["asked"]
    df["home"] = [f"{int(p)}, {c}" for p, c in zip(df["property_id"], df["city"])]
    gap = gap.sort_values("offer_pct", ascending=False)
    names = {t: f"{t} ({n})" for t, n in zip(gap["property_type"], gap["offers"])}
    df["row"] = df["type"].map(names)
    y = alt.Y("row:N", title=None, sort=list(names.values()), axis=alt.Axis(labelLimit=150))
    x = alt.X("pct:Q", title="Offer as a share of the asking price (%)",
              scale=alt.Scale(domain=[min(95.0, float(df["pct"].min()) - 0.5), 100.4], nice=False, zero=False),
              axis=alt.Axis(tickCount=6))
    dots = series(alt.Chart(df).mark_circle(size=150, opacity=0.85).encode(
        x=x, y=y, tooltip=[alt.Tooltip("home:N", title="Home"), alt.Tooltip("type:N", title="Type"),
                           alt.Tooltip("offered:Q", title="Offered (BHD)", format=",.0f"),
                           alt.Tooltip("asked:Q", title="Asking price (BHD)", format=",.0f"),
                           alt.Tooltip("pct:Q", title="Share (%)", format=".1f")]), "main series")
    marks = alt.Chart(pd.DataFrame({"pct": [overall]}))
    mean = series(marks.mark_rule(strokeWidth=2).encode(x=x), "accent")
    mean_label = value_labels(marks, align="right", baseline="bottom", dx=-6, fontWeight=600).encode(
        x=x, y=alt.value(-4), text=alt.value(f"average {overall:.1f}%"))
    asking = alt.Chart(pd.DataFrame({"pct": [100.0]}))
    full = series(asking.mark_rule(strokeDash=[4, 3]).encode(x=x), "muted")
    full_label = value_labels(asking, align="right", baseline="bottom", dx=6).encode(
        x=x, y=alt.value(-4), text=alt.value("asking price"))
    st.altair_chart(chart_layout((full + mean + dots + mean_label + full_label).properties(height=230, padding={"top": 24})))
    insight(f"Very close: **{overall:.1f}% of the asking price** on average over {count_label(total, 'agency offer')}, "
            f"and none below {float(df['pct'].min()):.1f}%.")
    source("gold.fact_viewing and dim_property (Databricks), one dot per offer. Agency only, because the franchise does "
           "not record the offered price. In brackets: offers. The axis does not start at 0.")


def show_price_m2():
    # One dot per home (query A) and a tick at each type's median; the cheapest home per m² is the
    # one lit dot. Each row label carries the count and the median, so the chart reads without colour.
    df = gold_frame(HOMES_SQL, HOMES_COLUMNS)
    df["price_m2"] = df["price"] / df["area"]
    df["home"] = [f"{int(p)} · {c}" for p, c in zip(df["property_id"], df["city"])]
    stats = (df.groupby("type")["price_m2"].agg(["median", "min", "max", "count"]).reset_index()
             .sort_values("median", ascending=False))
    stats["row"] = [f"{t} ({n}) · median {m:,.0f}" for t, n, m in zip(stats["type"], stats["count"], stats["median"])]
    df = df.merge(stats[["type", "row"]], on="type").sort_values(["type", "price_m2"])
    df["jitter"] = df.groupby("type").cumcount() % 3 - 1  # -1, 0, 1: close prices do not hide each other
    order = stats["row"].tolist()
    cheapest = df.loc[df["price_m2"].idxmin()]
    y = alt.Y("row:N", title=None, sort=order, axis=alt.Axis(labelLimit=240))
    dots = alt.Chart(df).mark_circle(size=70, opacity=0.9).encode(
        x=alt.X("price_m2:Q", title="Price per m² (BHD)", scale=alt.Scale(zero=False)),
        y=y, yOffset=alt.YOffset("jitter:Q", scale=alt.Scale(domain=[-2, 2])),
        tooltip=[alt.Tooltip("home:N", title="Home"), alt.Tooltip("type:N", title="Type"),
                 alt.Tooltip("price_m2:Q", title="BHD per m²", format=",.0f"),
                 alt.Tooltip("area:Q", title="Area (m²)", format=",.0f"),
                 alt.Tooltip("price:Q", title="Asking price (BHD)", format=",.0f")])
    ticks = series(alt.Chart(stats).mark_tick(thickness=3, size=26).encode(
        x="median:Q", y=y,
        tooltip=[alt.Tooltip("type:N", title="Type"),
                 alt.Tooltip("median:Q", title="Median BHD per m²", format=",.0f")]), "text")
    st.altair_chart(chart_layout((highlight(dots, "property_id", cheapest["property_id"]) + ticks)
                                 .properties(height=260)))
    multi = stats[stats["count"] > 1]  # one home is not a type median
    text = ""
    if len(multi) > 1:
        top, low = multi.iloc[0], multi.iloc[-1]
        widest = multi.loc[(multi["max"] - multi["min"]).idxmax()]
        text = (f"**{top['type']}s** cost the most per m²{' and vary the most' if widest['type'] == top['type'] else ''} "
                f"(BHD {top['min']:,.0f}–{top['max']:,.0f}, median {top['median']:,.0f}); "
                f"**{low['type'].lower()}s** the least (median {low['median']:,.0f}). ")
    for row in stats[stats["count"] == 1].itertuples():
        text += f"The one {row.type.lower()} is BHD {row.median:,.0f}. "
    insight(text + f"Cheapest home: **{cheapest['home'].replace(' · ', ' in ')}** "
                   f"(BHD {cheapest['price_m2']:,.0f} per m²).")
    source(f"gold.dim_property (Databricks): {len(df)} homes with an asking price and an area. Asking price ÷ "
           "area; the tick is each type's median.")


# --- Page: the key numbers, Sync now, then the charts --------------------------------------

show_kpis()
show_story()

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


# Sync now (the main button), right under the numbers that it updates, with the time of the last run and
# the row counts of each layer. After a sync the same counts are shown before and after.
panel = card("Is the warehouse up to date?", feature=True)
with panel:
    with st.container(horizontal=True, vertical_alignment="center"):
        st.button("Sync now", type="primary", disabled=st.session_state.running, on_click=on_sync_click)
        chip(last_run_label(before[3]))

if st.session_state.running:
    t0 = time.time()
    try:
        with panel, st.spinner("Copying both offices into the warehouse (2 to 4 minutes)..."):
            run_id = trigger_job()
            outcome = wait_for_run(run_id, timeout=600)
        if outcome == "SUCCESS":
            after = run_query(COUNTS_SQL)
            st.cache_data.clear()  # every page reads the new tables, not the 5-minute cache
            st.session_state.result = ("ok", round(time.time() - t0), before, after)
        else:
            st.session_state.result = ("fail", outcome)
    except Exception as e:
        st.session_state.result = ("error", type(e).__name__)
    finally:
        st.session_state.running = False
    st.rerun()

res = st.session_state.result
with panel:
    if res and res[0] == "ok":
        st.success(f"Job finished in {res[1]}s")
        sync_counts(LABELS[:3], res[2], res[3])
        source(f"bronze, staging and gold row counts (Databricks). {last_run_label(res[2][3])} before the sync, "
               f"{last_run_label(res[3][3]).replace('Last', 'last')} after it.")
    else:
        if res and res[0] == "fail":
            st.error(f"Job ended with: {res[1]}")
        elif res:
            st.error(f"Sync failed: {res[1]}")
        sync_counts(LABELS[:3], before)
        source("bronze, staging and gold row counts (Databricks), read when the page opens. Sync now runs the job "
               "sama_sync_now and shows the counts before and after.")

# One split for the three rows of charts, so their edges line up; the agents table needs the wider column.
SPLIT = [1.3, 1]
left, right = st.columns(SPLIT, gap="large")
with left:
    chart_card("Which office turns more viewings into offers?", show_funnel)
with right:
    chart_card("Which homes need a follow-up?", show_no_offer)
chart_card("Are viewings picking up or slowing down?", show_weekly)
left, right = st.columns(SPLIT, gap="large")
with left:
    chart_card("How many viewings end in an offer?", show_offer_rate)
with right:
    chart_card("On which days are viewings held?", show_heatmap)
left, right = st.columns(SPLIT, gap="large")
with left:
    chart_card("Which agents convert best?", show_agents)
with right:
    chart_card("How close do offers get to the asking price?", show_offer_gap)
chart_card("What does a m² cost by type?", show_price_m2)
next_page("pages/4_Buyer_Interest.py", "Buyer Interest", "What do buyers say about it?")
