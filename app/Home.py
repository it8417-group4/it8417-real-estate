# Entry page of the Streamlit app: live health check for all four databases.
# Each check connects, counts the rows of one table, and times the round trip.
# Secrets come from st.secrets only (Streamlit Cloud settings, or .streamlit/secrets.toml locally).
import sys
import time
from datetime import datetime
from pathlib import Path

import psycopg2
import streamlit as st
from databricks import sql as databricks_sql
from pymongo import MongoClient

sys.path.insert(0, str(Path(__file__).resolve().parent))  # app/, where the shared ui.py lives
from ui import apply_theme  # noqa: E402  (import after the path is set)

st.set_page_config(page_title="IT8417 Real Estate", layout="wide")
apply_theme()

st.title("IT8417 Real Estate Integration Dashboard")
st.write(
    "One dashboard over four databases: Supabase PostgreSQL (operational data), "
    "Databricks (warehouse), MongoDB Atlas (buyer interest) and pgvector (semantic search)."
)

# Dashboard pages, read from app/pages so the list stays current as teammates add pages.
# "3_Warehouse.py" -> "Warehouse"; the number only sets the sidebar order.
st.markdown("**Pages** (open them from the sidebar)")
for page in sorted((Path(__file__).parent / "pages").glob("*.py")):
    st.markdown(f"- {page.stem.split('_', 1)[-1].replace('_', ' ')}")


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


# --- Page ----------------------------------------------------------------------------------

st.subheader("Database health checks")

# Clearing the cache before the checks below run forces fresh connections on this rerun.
if st.button("Re-run checks"):
    for fn in CHECK_FUNCTIONS:
        fn.clear()


def show(name, what, res):
    # Green box with count and time, or red box with "not configured" / the error type.
    if res["ok"]:
        st.success(f"**{name}** — {what}: **{res['count']}** rows · {res['ms']} ms "
                   f"(checked {res['checked_at']})")
    else:
        st.error(f"**{name}** — {what}: failed ({res['message']})")


supabase_url = secret("SUPABASE_POOLER_URL")
db_host = secret("databricks", "host")
db_path = secret("databricks", "http_path")
db_token = secret("databricks", "token")
mongo_uri = secret("MONGODB_URI")
NOT_CONFIGURED = result(False, message="not configured")

# Checks run one after another; each has its own try/except inside, so one failing
# database never hides or breaks the others.
with st.spinner("Checking Supabase PostgreSQL..."):
    res = check_supabase(supabase_url) if supabase_url else NOT_CONFIGURED
show("Supabase PostgreSQL", "agency_listings.property", res)

with st.spinner("Checking Databricks (the SQL warehouse may need up to a minute to start)..."):
    res = check_databricks(db_host, db_path, db_token) if db_host and db_path and db_token else NOT_CONFIGURED
show("Databricks SQL warehouse", "real_estate.bronze.agency_listings__property", res)

with st.spinner("Checking MongoDB Atlas..."):
    res = check_mongodb(mongo_uri) if mongo_uri else NOT_CONFIGURED
show("MongoDB Atlas", "real_estate.property_interest", res)

with st.spinner("Checking pgvector..."):
    res = check_pgvector(supabase_url) if supabase_url else NOT_CONFIGURED
show("pgvector (Supabase)", "vector_store.property_embeddings", res)

st.caption("Results are cached for 60 seconds. Times are measured when a check actually runs "
           "(connect + count), so a cached result shows the time of its original check.")
