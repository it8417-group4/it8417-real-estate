# Entry page of the Streamlit app: key numbers and two charts for website users, then a live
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
from ui import (apply_theme, card, chart_layout, count_label, highlight, kpi_card, page_header,  # noqa: E402
                short_home, status_dot, value_labels)

st.set_page_config(page_title="IT8417 Real Estate", layout="wide")
apply_theme()

page_header("IT8417 Real Estate", "What are buyers doing right now?")
# Dashboard pages, read from app/pages so the list stays current as teammates add pages.
# "3_Warehouse.py" -> "Warehouse"; the number only sets the sidebar order.
pages = [page.stem.split('_', 1)[-1].replace('_', ' ')
         for page in sorted((Path(__file__).parent / "pages").glob("*.py"))]
st.caption(
    "One dashboard over four databases: Supabase PostgreSQL (operational data), "
    "Databricks (warehouse), MongoDB Atlas (buyer interest) and pgvector (semantic search). "
    "Pages in the sidebar: " + " · ".join(pages) + "."
)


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


def show_kpis():
    columns = st.columns(4)
    try:
        if not gold_ready():
            raise RuntimeError("not configured")
        with st.spinner("Reading the warehouse (it may need up to a minute to start)..."):
            k = gold_query(KPI_SQL, db_host, db_path, db_token).iloc[0]
    except Exception as e:
        reason = str(e) if str(e) == "not configured" else type(e).__name__
        st.error(f"Key numbers could not be loaded from the warehouse ({reason}). Try again in a minute.")
        return
    completed, offers = int(k["completed"]), int(k["offers"])
    # Offer rate on Completed viewings only; blank when there are none (no divide-by-zero).
    rate = f"{100 * offers / completed:.1f}%" if completed else "—"
    m2 = f"BHD {float(k['median_price_m2']):,.0f}" if pd.notna(k["median_price_m2"]) else "—"
    with columns[0]:
        kpi_card("Properties", f"{int(k['properties'])}", "agency + franchise, duplicates merged", dark=True)
    with columns[1]:
        kpi_card("Viewings", f"{completed}", "Completed viewings")
    with columns[2]:
        kpi_card("Offer rate", rate, f"{offers} offers ÷ {completed} Completed viewings")
    with columns[3]:
        kpi_card("Median price per m²", m2,
                 f"{int(k['priced_properties'])} of {int(k['properties'])} properties have price and area")


def show_weekdays():
    if not gold_ready():
        raise RuntimeError("not configured")
    df = gold_query(WEEKDAY_SQL, db_host, db_path, db_token)
    # weekday_name is text, so set the calendar order explicitly (Monday to Sunday).
    df = (df.set_index("weekday_name")["viewings"].reindex(WEEKDAYS, fill_value=0)
          .astype(int).rename_axis("weekday").reset_index())
    busiest = df.loc[df["viewings"].idxmax(), "weekday"]
    bars = alt.Chart(df).mark_bar().encode(
        x=alt.X("weekday:N", title="Weekday", sort=WEEKDAYS,
                  axis=alt.Axis(labelAngle=0, labelExpr="slice(datum.label, 0, 3)")),  # Mon, Tue, ...
        y=alt.Y("viewings:Q", title="Viewings (count)", axis=alt.Axis(tickMinStep=1)),
        tooltip=[alt.Tooltip("weekday:N", title="Weekday"), alt.Tooltip("viewings:Q", title="Viewings")],
    )
    labels = value_labels(bars, baseline="bottom", dy=-4).encode(text="viewings:Q")
    st.altair_chart(chart_layout(highlight(bars, "weekday", busiest) + labels))
    st.caption(f"Completed viewings only. Busiest day: {busiest}. "
               "Live data, including test viewings; report counts use the 23 Nov reference run.")


def show_watched():
    if not mongo_uri:
        raise RuntimeError("not configured")
    df = watched_properties(mongo_uri)
    # Only homes with at least one favourite or comment; top 5 by favourites, ties by comments.
    df = df[(df["favourites"] > 0) | (df["comments"] > 0)]
    if df.empty:
        st.info("No favourites or comments yet.")
        return
    df = df.sort_values(["favourites", "comments", "property_id"], ascending=[False, False, True]).head(5)
    df = df.assign(label=df.apply(lambda r: f"{r.favourites} · {count_label(r.comments, 'comment')}", axis=1))
    order = df["home"].tolist()
    bars = alt.Chart(df).mark_bar().encode(
        x=alt.X("favourites:Q", title="Favourites (count)", axis=alt.Axis(tickMinStep=1)),
        y=alt.Y("home:N", title="Property", sort=order, axis=alt.Axis(labelLimit=260)),
        tooltip=[alt.Tooltip("address:N", title="Address"), alt.Tooltip("favourites:Q", title="Favourites"),
                 alt.Tooltip("comments:Q", title="Comments")],
    )
    labels = value_labels(bars, align="left", dx=4).encode(text="label:N")
    chart = (highlight(bars, "home", order[0]) + labels).properties(padding={"right": 130}, height={"step": 28})  # room for the labels
    st.altair_chart(chart_layout(chart))
    st.caption("Top 5 by favourites (ties by comments), with the number of comments. Source: MongoDB.")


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

show_kpis()
left, right = st.columns(2)
with left:
    chart_section("When do buyers come to view?", show_weekdays, "the warehouse")
with right:
    chart_section("Which properties are buyers watching?", show_watched, "MongoDB")

st.divider()
st.markdown("**Database health checks**")

# Clearing the cache before the checks below run forces fresh connections on this rerun.
if st.button("Re-run checks"):
    for fn in CHECK_FUNCTIONS:
        fn.clear()


def show(column, name, what, res):
    # One small check: a tick with the row count and time, or a cross with "not configured" /
    # the error type, so the state never depends on colour alone.
    if res["ok"]:
        detail = f"{what} · {res['count']} rows · {res['ms']} ms (checked {res['checked_at']})"
    else:
        detail = f"{what} · failed ({res['message']})"
    column.html(f'<div style="font-size:.85rem; line-height:1.4;">{status_dot(res["ok"])}'
                f'<strong>{escape(name)}</strong><br><span style="opacity:.8;">{escape(detail)}</span></div>')


# Checks run one after another; each has its own try/except inside, so one failing
# database never hides or breaks the others.
check_columns = st.columns(4)
with st.spinner("Checking Supabase PostgreSQL..."):
    res = check_supabase(supabase_url) if supabase_url else NOT_CONFIGURED
show(check_columns[0], "Supabase PostgreSQL", "agency_listings", res)

with st.spinner("Checking Databricks (the SQL warehouse may need up to a minute to start)..."):
    res = check_databricks(db_host, db_path, db_token) if db_host and db_path and db_token else NOT_CONFIGURED
show(check_columns[1], "Databricks SQL warehouse", "bronze.agency_listings__property", res)

with st.spinner("Checking MongoDB Atlas..."):
    res = check_mongodb(mongo_uri) if mongo_uri else NOT_CONFIGURED
show(check_columns[2], "MongoDB Atlas", "property_interest", res)

with st.spinner("Checking pgvector..."):
    res = check_pgvector(supabase_url) if supabase_url else NOT_CONFIGURED
show(check_columns[3], "pgvector (Supabase)", "vector_store.property_embeddings", res)

st.caption("Results are cached for 60 seconds. Times are measured when a check actually runs "
           "(connect + count), so a cached result shows the time of its original check.")
