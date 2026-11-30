# Semantic search page (S5, Flow 6).
# Finds properties whose description is closest in meaning to the user's text, using the
# Gemini embeddings stored in pgvector, then shows price and agent from agency_listings.
# All search logic lives in vector/semantic_search.py; this page only adds the UI.
import sys
from pathlib import Path

import pandas as pd
import psycopg2
import streamlit as st
from google import genai
from google.genai import errors as genai_errors

# Make vector/ importable. parents[2] is the repo root (this file is app/pages/<file>), so the
# path works both locally and on Streamlit Cloud, whatever folder the app is started from.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vector"))
from semantic_search import search  # noqa: E402  (import after the path is set)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/, where the shared ui.py lives
from ui import apply_theme  # noqa: E402  (import after the path is set)

EXAMPLE_QUERY = "3-bedroom near the beach with a garden"

st.set_page_config(page_title="Semantic Search", layout="wide")
apply_theme()
st.title("Semantic Search")
st.caption(
    "Searches property descriptions by meaning (Gemini embeddings in pgvector, ranked by "
    "cosine distance) and enriches each match with price and agent from agency_listings."
)


def secret(name):
    # Secrets come from Streamlit (Cloud settings or local .streamlit/secrets.toml).
    # Only the key name is ever shown, never the value.
    try:
        return st.secrets[name]
    except Exception:
        st.error(f"{name} is not set in Streamlit secrets.")
        st.stop()


@st.cache_resource
def get_client():
    # One Gemini client for the whole app, reused across reruns and users.
    return genai.Client(api_key=secret("GEMINI_API_KEY"))


@st.cache_resource
def get_connection():
    # One shared database connection: the Supabase session pooler allows only a few.
    # autocommit = each query is its own transaction, so no transaction is left open.
    conn = psycopg2.connect(secret("SUPABASE_POOLER_URL"), sslmode="require", connect_timeout=15)
    conn.autocommit = True
    return conn


def fresh_connection():
    # Drop the cached connection and open a new one (used when the old one is closed/broken).
    get_connection.clear()
    return get_connection()


@st.cache_data(ttl=300, show_spinner=False)
def cached_search(query_text, k):
    # Cached for 5 minutes per (query text, k), so repeating a search costs no Gemini quota.
    # Exceptions are not cached, so a failed search is retried next time.
    conn = get_connection()
    if conn.closed:
        conn = fresh_connection()
    try:
        return search(conn, get_client(), query_text, k)
    except (psycopg2.OperationalError, psycopg2.InterfaceError):
        # The pooler may have dropped an idle connection: reconnect once and retry.
        return search(fresh_connection(), get_client(), query_text, k)


def dash(value):
    # Missing values (NULL in the database) are shown as an em dash.
    return "—" if value is None else value


def results_table(results):
    # One row per match; similarity = 1 - cosine distance, shown as a percentage.
    return pd.DataFrame(
        {
            "rank": range(1, len(results) + 1),
            "similarity": [f"{r['similarity']:.1%}" for r in results],
            "property_id": [r["property_id"] for r in results],
            "address": [r["address"] for r in results],
            "city": [r["city"] for r in results],
            "property type": [dash(r["property_type"]) for r in results],
            "bedrooms": [str(dash(r["bedrooms"])) for r in results],
            "asking price": ["—" if r["price"] is None else f"BHD {r['price']:,.0f}" for r in results],
            "agent": [dash(r["agent"]) for r in results],
        }
    )


# --- Inputs ---
query = st.text_input("What are you looking for?", placeholder=EXAMPLE_QUERY)
k = st.slider("Number of results", min_value=1, max_value=10, value=5)

# --- Search ---
if st.button("Search", type="primary"):
    if not query.strip():
        st.info("Type a description of the property you want, e.g. " f"“{EXAMPLE_QUERY}”.")
    else:
        try:
            with st.spinner("Searching..."):
                results = cached_search(query.strip(), k)
        except genai_errors.APIError as e:
            # Short message only: the HTTP code helps debugging, the key is never included.
            st.error(f"Gemini embedding request failed (HTTP {e.code}). Try again shortly.")
        except psycopg2.Error as e:
            # Database errors can contain the host name, so show only the error type.
            st.error(f"Database query failed ({type(e).__name__}). Try again shortly.")
        else:
            if not results:
                st.warning("No matching properties found. Have the descriptions been embedded?")
            else:
                st.dataframe(results_table(results), hide_index=True, width="stretch")
