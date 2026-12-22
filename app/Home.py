# Entry page of the Streamlit app: key numbers and charts for website users, then a live
# health check for all four databases. Each check connects, counts the rows of one table, and
# times the round trip. The charts read gold (Databricks) and MongoDB, each cached with its own
# error message, so the page still loads if a database is asleep.
# Secrets come from st.secrets only (Streamlit Cloud settings, or .streamlit/secrets.toml locally).
import sys
import time
from datetime import datetime
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import psycopg2
import streamlit as st
from databricks import sql as databricks_sql
from pymongo import MongoClient

sys.path.insert(0, str(Path(__file__).resolve().parent))  # app/, where the shared ui.py lives
from ui import (apply_theme, card, chart_layout, count_label, highlight, insight, label,  # noqa: E402
                page_header, ranked_list, series, short_home, source, stat_strip, status_dot, value_labels)
from visuals import area_map, street  # noqa: E402

st.set_page_config(page_title="IT8417 Real Estate", page_icon=":material/window:", layout="wide")
apply_theme()

# The page's promise on the left; where to go next on the right, for buyers and for managers.
intro, buyers, managers = st.container(key="ui-hero").columns([2.3, 1, 1.05], gap="medium", vertical_alignment="bottom")
with intro:
    page_header(
        "For home buyers and office managers in Bahrain",
        "Find the right home. Run both offices well.",
        "One dashboard over four databases: Supabase PostgreSQL (listings and viewings), Databricks "
        "(warehouse), MongoDB Atlas (buyer interest) and pgvector (semantic search).",
    )
with buyers:
    label("I want a home")
    st.page_link("pages/5_Semantic_Search.py", label="Describe a home", icon=":material/search:")
    st.page_link("pages/4_Buyer_Interest.py", label="What buyers love", icon=":material/favorite:")
with managers:
    label("I run an office")
    st.page_link("pages/3_Warehouse.py", label="Viewings and offers", icon=":material/insights:")
    st.page_link("pages/1_Operational.py", label="Add a viewing", icon=":material/add_circle:")


# --- Secrets -------------------------------------------------------------------------------

def secret(*path):
    # Look up a secret, e.g. secret("MONGODB_URI") or secret("databricks", "host").
    # Returns None if it is missing or still a "<placeholder>" from secrets.toml.example,
    # so the check can say "not configured" instead of failing on a fake value.
    try:
        value = st.secrets
        for key in path:
            value = value[key]
    except Exception:  # no secrets file, missing key or missing [databricks] section
        return None
    if not value or str(value).startswith("<"):
        return None
    return value


# --- Checks --------------------------------------------------------------------------------
# Each check returns a small dict and never raises: any error becomes {"ok": False, ...}
# holding only the error TYPE, because messages can contain the host or user name.
# Results are cached for 60 s, so reruns (every click on the page) do not reconnect.

def result(ok, count=None, ms=None, message=""):
    return {"ok": ok, "count": count, "ms": ms, "message": message,
            "checked_at": datetime.now().strftime("%H:%M:%S")}


def timed(fn):
    # Run fn() and return (its value, elapsed milliseconds).
    start = time.perf_counter()
    value = fn()
    return value, round((time.perf_counter() - start) * 1000)


def postgres_count(url, table):
    # Short-lived connection: open, count, close (the session pooler has few slots).
    conn = psycopg2.connect(url, sslmode="require", connect_timeout=5)
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT count(*) FROM {table}")
            return cur.fetchone()[0]
    finally:
        conn.close()


@st.cache_data(ttl=60, show_spinner=False)
def check_supabase(url):
    try:
        count, ms = timed(lambda: postgres_count(url, "agency_listings.property"))
        return result(True, count, ms)
    except Exception as e:
        return result(False, message=type(e).__name__)


@st.cache_data(ttl=60, show_spinner=False)
def check_pgvector(url):
    # Same Supabase database, different schema: the embeddings written by vector/01_embed_properties.py.
    try:
        count, ms = timed(lambda: postgres_count(url, "vector_store.property_embeddings"))
        return result(True, count, ms)
    except Exception as e:
        return result(False, message=type(e).__name__)


def databricks_count(host, http_path, token):
    # server_hostname must be the bare host, so strip "https://" if the secret includes it
    # (the Warehouse page uses the full URL form). A stopped serverless warehouse can take
    # up to a minute to start, so the connector may retry for up to 60 s.
    hostname = host.removeprefix("https://").removeprefix("http://").rstrip("/")
    with databricks_sql.connect(
        server_hostname=hostname,
        http_path=http_path,
        access_token=token,
        _retry_stop_after_attempts_duration=60,
    ) as conn, conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM real_estate.bronze.agency_listings__property")
        return cur.fetchone()[0]


@st.cache_data(ttl=60, show_spinner=False)
def check_databricks(host, http_path, token):
    try:
        count, ms = timed(lambda: databricks_count(host, http_path, token))
        return result(True, count, ms)
    except Exception as e:
        return result(False, message=type(e).__name__)


def mongo_count(uri):
    # serverSelectionTimeoutMS: give up after 5 s if no Atlas server answers.
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    try:
        return client["real_estate"]["property_interest"].count_documents({})
    finally:
        client.close()


@st.cache_data(ttl=60, show_spinner=False)
def check_mongodb(uri):
    try:
        count, ms = timed(lambda: mongo_count(uri))
        return result(True, count, ms)
    except Exception as e:
        return result(False, message=type(e).__name__)


CHECK_FUNCTIONS = (check_supabase, check_databricks, check_mongodb, check_pgvector)


# --- Charts: gold and MongoDB reads ----------------------------------------------------------

GOLD = "real_estate.gold"
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

KPI_SQL = f"""
SELECT
  (SELECT count(*) FROM {GOLD}.dim_property) AS properties,
  (SELECT count_if(viewing_status = 'Completed') FROM {GOLD}.fact_viewing) AS completed,
  (SELECT count_if(viewing_status = 'Completed' AND offer_made) FROM {GOLD}.fact_viewing) AS offers,
  (SELECT median(asking_price / area_sqm) FROM {GOLD}.dim_property
    WHERE asking_price IS NOT NULL AND area_sqm > 0) AS median_price_m2,
  (SELECT count(*) FROM {GOLD}.dim_property
    WHERE asking_price IS NOT NULL AND area_sqm > 0) AS priced_properties
"""

# Query A: one row per home with an asking price and an area (read-only). The Warehouse page
# uses the same query for its price per m² dots.
HOMES_SQL = f"""
SELECT canonical_property_id, address, city, property_type, bedrooms, area_sqm, asking_price
FROM {GOLD}.dim_property
WHERE asking_price IS NOT NULL AND area_sqm > 0
"""

# Query C: every home with its Completed viewings and the offers made at them, for the street (read-only).
STREET_SQL = f"""
SELECT p.canonical_property_id AS id, p.address, p.city, p.property_type AS type,
       p.area_sqm AS area, p.asking_price AS price,
       count_if(f.viewing_status = 'Completed') AS completed,
       count_if(f.viewing_status = 'Completed' AND f.offer_made) AS offers
FROM {GOLD}.dim_property p
LEFT JOIN {GOLD}.fact_viewing f ON f.property_key = p.property_key
GROUP BY p.canonical_property_id, p.address, p.city, p.property_type, p.area_sqm, p.asking_price
"""

# Query B: Completed viewings and offers per week (weeks start on Monday) and office, with the
# date of the last viewing (read-only). The Warehouse page uses the same query for its weekly line.
WEEKLY_SQL = f"""
SELECT CAST(date_trunc('WEEK', d.full_date) AS DATE) AS week_start, o.office_name AS office,
       count(*) AS completed, count_if(f.offer_made) AS offers,
       (SELECT max(d2.full_date) FROM {GOLD}.fact_viewing f2
        JOIN {GOLD}.dim_date d2 ON d2.date_key = f2.date_key) AS last_date
FROM {GOLD}.fact_viewing f
JOIN {GOLD}.dim_date d ON d.date_key = f.date_key
JOIN {GOLD}.dim_office o ON o.office_key = f.office_key
WHERE f.viewing_status = 'Completed'
GROUP BY CAST(date_trunc('WEEK', d.full_date) AS DATE), o.office_name
"""

# A shape per property type, so the scatter reads without colour.
TYPE_SHAPES = {"Apartment": "circle", "Villa": "square", "Townhouse": "triangle-up", "Penthouse": "diamond"}

WEEKDAY_SQL = f"""
SELECT d.weekday_name, count(*) AS viewings
FROM {GOLD}.fact_viewing f
JOIN {GOLD}.dim_date d ON d.date_key = f.date_key
WHERE f.viewing_status = 'Completed'
GROUP BY d.weekday_name
"""


@st.cache_data(ttl=300, show_spinner=False)
def gold_query(sql, host, http_path, token):
    # One gold query as a DataFrame, cached for 5 minutes. Errors are never cached.
    hostname = host.removeprefix("https://").removeprefix("http://").rstrip("/")
    with databricks_sql.connect(
        server_hostname=hostname,
        http_path=http_path,
        access_token=token,
        _retry_stop_after_attempts_duration=60,
    ) as conn, conn.cursor() as cur:
        cur.execute(sql)
        columns = [col[0] for col in cur.description]
        return pd.DataFrame([list(row) for row in cur.fetchall()], columns=columns)


@st.cache_data(ttl=60, show_spinner=False)
def watched_properties(uri):
    # Favourites and comment counts per property from MongoDB property_interest.
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    try:
        docs = client["real_estate"]["property_interest"].find(
            {}, {"address": 1, "favorites": 1, "buyer_comments": 1})
        rows = [{"property_id": d["_id"], "home": short_home(d["_id"], d.get("address")),
                 "address": d.get("address", ""),
                 "favourites": int(d.get("favorites") or 0),
                 "comments": len(d.get("buyer_comments") or [])} for d in docs]
    finally:
        client.close()
    return pd.DataFrame(rows, columns=["property_id", "home", "address", "favourites", "comments"])


def gold_ready():
    return bool(db_host and db_path and db_token)


def day_month(value):
    # "26 Oct": the day without a leading zero, on every platform.
    value = pd.Timestamp(value)
    return f"{value.day} {value:%b}"


def weekly_completed():
    # Query B as Completed viewings per week for both offices together, oldest first, from the
    # first week to the week of the last viewing; a week with none is 0.
    df = gold_query(WEEKLY_SQL, db_host, db_path, db_token)
    if df.empty:
        return pd.Series(dtype=int)
    df["week_start"] = pd.to_datetime(df["week_start"])
    last = pd.Timestamp(df["last_date"].max())
    weeks = pd.date_range(df["week_start"].min(), last - pd.Timedelta(days=last.weekday()), freq="W-MON")
    return df.groupby("week_start")["completed"].sum().reindex(weeks, fill_value=0).astype(int)


def show_street():
    if not gold_ready():
        raise RuntimeError("not configured")
    df = gold_query(STREET_SQL, db_host, db_path, db_token)
    df["area"] = df["area"].astype(float)
    df["price"] = df["price"].astype(float)
    waiting = df[df["offers"] == 0]
    street(df)
    if waiting.empty:
        insight("Every home has had an offer.")
    else:
        priced = waiting[waiting["price"].notna()].sort_values(["price", "id"])
        text = f"**{len(waiting)} of {len(df)} homes** still have their lights on: no offer yet."
        if len(priced):
            low = priced.iloc[0]
            text += (f" The lowest price among them is {low['type'].lower()} {int(low['id'])} in {low['city']}, "
                     f"BHD {low['price']:,.0f}.")
        insight(text)
    no_area = int((df["price"].notna() & df["area"].isna()).sum())
    source("gold.dim_property and fact_viewing (Databricks), agency and franchise with duplicates merged. An offer "
           "counts when it was made at a Completed viewing."
           + (f" {no_area} homes have no recorded area and are drawn at the usual width of their type." if no_area else ""))


def show_kpis():
    try:
        if not gold_ready():
            raise RuntimeError("not configured")
        with st.spinner("Reading the warehouse (it may need up to a minute to start)..."):
            k = gold_query(KPI_SQL, db_host, db_path, db_token).iloc[0]
    except Exception as e:
        reason = str(e) if str(e) == "not configured" else type(e).__name__
        st.error(f"Key numbers could not be loaded from the warehouse ({reason}). Try again in a minute.")
        return
    try:  # the weekly bars beside the Completed viewings are extra: the figure shows without them
        with st.spinner("Reading the warehouse (it may need up to a minute to start)..."):
            weekly = weekly_completed()
    except Exception:
        weekly = pd.Series(dtype=int)
    completed, offers = int(k["completed"]), int(k["offers"])
    # Offer rate on Completed viewings only; blank when there are none (no divide-by-zero).
    rate = f"{100 * offers / completed:.1f}%" if completed else "—"
    m2 = f"BHD {float(k['median_price_m2']):,.0f}" if pd.notna(k["median_price_m2"]) else "—"
    viewings = {"label": "Completed viewings", "value": completed, "note": "both offices"}
    if len(weekly) > 1:
        peak, top = weekly.idxmax(), int(weekly.max())
        viewings.update(note=f"both offices, peak {top} in the week of {day_month(peak)}", spark=weekly.tolist(),
                        spark_label=(f"Completed viewings per week, from the week of {day_month(weekly.index[0])} "
                                     f"to the week of {day_month(weekly.index[-1])}; peak {top} in the week of "
                                     f"{day_month(peak)}"))
    stat_strip([
        {"label": "Homes", "value": int(k["properties"]), "note": "agency and franchise, duplicates merged"},
        viewings,
        {"label": "Offer rate", "value": rate, "note": f"{offers} of {completed} Completed viewings"},
        {"label": "Median price per m²", "value": m2,
         "note": f"{int(k['priced_properties'])} of {int(k['properties'])} homes have price and area"},
    ])


def show_map():
    if not gold_ready():
        raise RuntimeError("not configured")
    df = gold_query(HOMES_SQL, db_host, db_path, db_token)
    df["price_m2"] = df["asking_price"].astype(float) / df["area_sqm"].astype(float)
    areas = df.groupby("city")["price_m2"].agg(median_m2="median", homes="size").reset_index()
    chart, missing = area_map(areas)
    st.altair_chart(chart_layout(chart))
    low, high = areas.loc[areas["median_m2"].idxmin()], areas.loc[areas["median_m2"].idxmax()]
    insight(f"In **{low['city']}**: BHD {low['median_m2']:,.0f} per m². {high['city']} costs the most, "
            f"BHD {high['median_m2']:,.0f}.")
    source("gold.dim_property (Databricks), median asking price per m² of each area (one to three homes each). Larger "
           "circle = higher price. Schematic map: one hand-placed point per area, not the position of any home."
           + (f" Not on the map: {', '.join(missing)}." if missing else ""))


def show_weekdays():
    if not gold_ready():
        raise RuntimeError("not configured")
    df = gold_query(WEEKDAY_SQL, db_host, db_path, db_token)
    # weekday_name is text, so set the calendar order explicitly (Monday to Sunday).
    df = (df.set_index("weekday_name")["viewings"].reindex(WEEKDAYS, fill_value=0)
          .astype(int).rename_axis("weekday").reset_index())
    busiest = df.loc[df["viewings"].idxmax(), "weekday"]
    quietest = df.loc[df["viewings"].idxmin()]
    bars = alt.Chart(df).mark_bar(cornerRadiusEnd=2).encode(
        x=alt.X("weekday:N", title="Weekday", sort=WEEKDAYS,
                  scale=alt.Scale(paddingInner=0.45, paddingOuter=0.2), axis=alt.Axis(labelAngle=0, labelExpr="slice(datum.label, 0, 3)")),  # Mon, Tue, ...
        y=alt.Y("viewings:Q", title="Viewings (count)", axis=alt.Axis(tickMinStep=1, tickCount=4)),
        tooltip=[alt.Tooltip("weekday:N", title="Weekday"), alt.Tooltip("viewings:Q", title="Viewings")],
    )
    labels = value_labels(bars, baseline="bottom", dy=-4).encode(text="viewings:Q")
    st.altair_chart(chart_layout(highlight(bars, "weekday", busiest) + labels))
    insight(f"**{busiest}** is the busiest day ({count_label(int(df['viewings'].max()), 'viewing')}); "
            f"{quietest['weekday']} is the quietest ({int(quietest['viewings'])}).")
    source("gold.fact_viewing and dim_date (Databricks), Completed viewings. Live data, including "
           "test viewings; report counts use the 23 Nov reference run.")


def show_space_for_money():
    # One dot per home: area against asking price. The dashed line is the median price per m²,
    # so a home under it gives more space for the money; the best value is the one lit dot.
    if not gold_ready():
        raise RuntimeError("not configured")
    df = gold_query(HOMES_SQL, db_host, db_path, db_token)
    df["area_sqm"] = df["area_sqm"].astype(float)
    df["asking_price"] = df["asking_price"].astype(float)
    df["price_m2"] = df["asking_price"] / df["area_sqm"]
    df["home"] = [short_home(i, a) for i, a in zip(df["canonical_property_id"], df["address"])]
    median = float(df["price_m2"].median())
    best = df.loc[df["price_m2"].idxmin()]
    types = [t for t in TYPE_SHAPES if t in set(df["property_type"])]
    types += sorted(set(df["property_type"]) - set(types))
    points = alt.Chart(df).mark_point(filled=True, size=80, opacity=0.9).encode(
        x=alt.X("area_sqm:Q", title="Area (m²)", scale=alt.Scale(zero=False), axis=alt.Axis(grid=False, tickCount=6)),
        y=alt.Y("asking_price:Q", title="Asking price (BHD)",
                axis=alt.Axis(format="~s", tickCount=5, labelExpr="datum.value == 0 ? '0' : datum.label")),  # 0, 50k, 100k
        shape=alt.Shape("property_type:N", title="Type", legend=alt.Legend(columns=2),
                        scale=alt.Scale(domain=types, range=[TYPE_SHAPES.get(t, "cross") for t in types])),
        tooltip=[alt.Tooltip("home:N", title="Home"), alt.Tooltip("property_type:N", title="Type"),
                 alt.Tooltip("area_sqm:Q", title="Area (m²)", format=",.0f"),
                 alt.Tooltip("asking_price:Q", title="Asking price (BHD)", format=",.0f"),
                 alt.Tooltip("price_m2:Q", title="BHD per m²", format=",.0f")],
    )
    line = pd.DataFrame({"area_sqm": [df["area_sqm"].min(), df["area_sqm"].max()]})
    line["asking_price"] = median * line["area_sqm"]
    median_line = series(alt.Chart(line).mark_line(strokeDash=[6, 4], strokeWidth=1.5).encode(
        x="area_sqm:Q", y="asking_price:Q"), "muted")
    median_label = value_labels(alt.Chart(line.head(1)), align="left", baseline="top", dx=4, dy=10).encode(
        x="area_sqm:Q", y="asking_price:Q", text=alt.value(f"Median BHD {median:,.0f} per m²"))
    best_label = value_labels(alt.Chart(df.loc[[best.name]]), align="left", baseline="top", dx=8, dy=6).encode(
        x="area_sqm:Q", y="asking_price:Q",
        text=alt.value(f"{best['canonical_property_id']} · BHD {best['price_m2']:,.0f} per m²"))
    chart = (median_line + highlight(points, "canonical_property_id", best["canonical_property_id"])
             + median_label + best_label).properties(height=390)
    st.altair_chart(chart_layout(chart))
    below = 100 * (1 - best["price_m2"] / median)
    insight(f"Best value: **{best['property_type'].lower()} {best['canonical_property_id']} in {best['city']}**, "
            f"{best['area_sqm']:,.0f} m² for BHD {best['asking_price']:,.0f} (BHD {best['price_m2']:,.0f} per m², "
            f"{below:.0f}% below the median). Homes under the dashed line give more space for the money.")
    source(f"gold.dim_property (Databricks): {len(df)} homes with an asking price and an area. "
           "Dashed line: the median asking price per m².")


def show_watched():
    if not mongo_uri:
        raise RuntimeError("not configured")
    df = watched_properties(mongo_uri)
    # Only homes with at least one favourite or comment. Top 4 by buyer interest (favourites +
    # comments), ties by favourites; the bar shows the same total, so no listed home has an empty bar.
    df = df[(df["favourites"] > 0) | (df["comments"] > 0)]
    if df.empty:
        st.info("No favourites or comments yet.")
        return
    df = df.assign(interest=df["favourites"] + df["comments"])
    df = df.sort_values(["interest", "favourites", "property_id"], ascending=[False, False, True]).head(4)
    ranked_list(((r.home, f"♥ {int(r.favourites)} · {count_label(int(r.comments), 'comment')}", r.interest)
                 for r in df.itertuples()), "Homes buyers are watching")
    top = df.iloc[0]
    insight(f"**{top['home']}** has the most buyer interest: ♥ {int(top['favourites'])} and "
            f"{count_label(int(top['comments']), 'comment')}. Ranked by favourites plus comments.")
    source("MongoDB Atlas, property_interest (favourites and buyer comments).")


def chart_section(question, show_fn, source):
    # Each chart has its own card and its own error message.
    with card(question):
        try:
            with st.spinner(f"Reading {source}..."):
                show_fn()
        except Exception as e:
            reason = str(e) if str(e) == "not configured" else type(e).__name__
            st.error(f"This chart could not be loaded from {source} ({reason}). Try again in a minute.")


# --- Page ----------------------------------------------------------------------------------

supabase_url = secret("SUPABASE_POOLER_URL")
db_host = secret("databricks", "host")
db_path = secret("databricks", "http_path")
db_token = secret("databricks", "token")
mongo_uri = secret("MONGODB_URI")
NOT_CONFIGURED = result(False, message="not configured")

chart_section("Which homes are still waiting for an offer?", show_street, "the warehouse")
show_kpis()
st.space("small")
map_col, value_col = st.container(key="ui-pair-1").columns([1, 1.25], gap="large")
with map_col:
    chart_section("Where does a square metre cost least?", show_map, "the warehouse")
with value_col:
    chart_section("Which homes give the most space for the money?", show_space_for_money, "the warehouse")
weekday_col, watched_col = st.container(key="ui-pair-2").columns([1.25, 1], gap="large")
with weekday_col:
    chart_section("When do buyers come to view?", show_weekdays, "the warehouse")
with watched_col:
    chart_section("Which homes are buyers watching?", show_watched, "MongoDB")

checks = card("Are the four databases awake?", feature=True)
# Clearing the cache before the checks below run forces fresh connections on this rerun.
if checks.button("Re-run checks"):
    for fn in CHECK_FUNCTIONS:
        fn.clear()


def show(column, name, what, res):
    # One small check: a tick with the row count and time, or a cross with "not configured" /
    # the error type, so the state never depends on colour alone.
    if res["ok"]:
        detail = f"{what}, {res['count']} rows in {res['ms']} ms (checked {res['checked_at']})"
    else:
        detail = f"{what}, failed ({res['message']})"
    column.html(f'<p class="ui-insight">{status_dot(res["ok"])}<strong>{escape(name)}</strong></p>'
                f'<p class="ui-source">{escape(detail)}</p>')


# Checks run one after another; each has its own try/except inside, so one failing
# database never hides or breaks the others.
check_columns = checks.columns(4)
with checks, st.spinner("Checking Supabase PostgreSQL..."):
    res = check_supabase(supabase_url) if supabase_url else NOT_CONFIGURED
show(check_columns[0], "Supabase PostgreSQL", "agency_listings", res)

with checks, st.spinner("Checking Databricks (the SQL warehouse may need up to a minute to start)..."):
    res = check_databricks(db_host, db_path, db_token) if db_host and db_path and db_token else NOT_CONFIGURED
show(check_columns[1], "Databricks SQL warehouse", "bronze.agency_listings__property", res)

with checks, st.spinner("Checking MongoDB Atlas..."):
    res = check_mongodb(mongo_uri) if mongo_uri else NOT_CONFIGURED
show(check_columns[2], "MongoDB Atlas", "property_interest", res)

with checks, st.spinner("Checking pgvector..."):
    res = check_pgvector(supabase_url) if supabase_url else NOT_CONFIGURED
show(check_columns[3], "pgvector (Supabase)", "vector_store.property_embeddings", res)

checks.caption("Results are cached for 60 seconds. Times are measured when a check actually runs "
           "(connect + count), so a cached result shows the time of its original check.")
