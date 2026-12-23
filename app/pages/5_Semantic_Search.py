# Semantic search page (S5, Flow 6).
# Finds properties whose description is closest in meaning to the user's text, using the
# MiniLM embeddings stored in pgvector, then shows price and agent from agency_listings.
# All search logic lives in vector/semantic_search.py; this page only adds the UI.
import sys
from pathlib import Path

import pandas as pd
import psycopg2
import streamlit as st

# Make vector/ importable. parents[2] is the repo root (this file is app/pages/<file>), so the
# path works both locally and on Streamlit Cloud, whatever folder the app is started from.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "vector"))
from semantic_search import load_model, search  # noqa: E402  (import after the path is set)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/, where the shared ui.py lives
from ui import (STORY_HOME, apply_theme, card, count_label, insight, next_page, page_header,  # noqa: E402
                result_cards, source, stop_page, story, story_on)

EXAMPLE_QUERY = "3-bedroom near the beach with a garden"
# The example buttons under the search box: each fills the box and runs the same search.
EXAMPLES = [EXAMPLE_QUERY, "villa with a private pool", "small apartment for a single professional"]

st.set_page_config(page_title="Semantic Search", page_icon=":material/window:", layout="wide")
apply_theme()
page_header(
    "For home buyers",
    "Which homes match what you are looking for?",
    "Write it the way you would say it. The search compares the meaning of your words with every home's "
    "description (MiniLM vectors in pgvector) and adds the price and the agent from agency_listings.",
)
story(6, f"A new buyer has never heard of home {STORY_HOME}. They only describe what they want. Will the search find it?")


def secret(name):
    # Secrets come from Streamlit (Cloud settings or local .streamlit/secrets.toml).
    # Only the key name is ever shown, never the value.
    try:
        return st.secrets[name]
    except Exception:
        st.error(f"{name} is not set in Streamlit secrets.")
        stop_page()


@st.cache_resource(show_spinner="Loading the search model...")
def get_model():
    # One copy of the local MiniLM model for the whole app, shared by every rerun and user.
    # It takes a few hundred MB of memory, so it must not be loaded once per visitor.
    return load_model()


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
def cached_search(query_text, k, _model):
    # Cached for 5 minutes per (query text, k), so repeating a search is instant.
    # _model is left out of the cache key (leading underscore) because it never changes.
    # Exceptions are not cached, so a failed search is retried next time.
    conn = get_connection()
    if conn.closed:
        conn = fresh_connection()
    try:
        return search(conn, _model, query_text, k)
    except (psycopg2.OperationalError, psycopg2.InterfaceError):
        # The pooler may have dropped an idle connection: reconnect once and retry.
        return search(fresh_connection(), _model, query_text, k)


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


def match_detail(r):
    # City, type and bedrooms, then price and agent; missing values are left out.
    parts = [r["city"], r["property_type"]]
    if r["bedrooms"] is not None:
        parts.append(count_label(r["bedrooms"], "bedroom"))
    parts.append("no listing price" if r["price"] is None else f"BHD {r['price']:,.0f}")
    if r["agent"] is not None:
        parts.append(f"agent {r['agent']}")
    return " · ".join(str(p) for p in parts if p is not None)


def show_results(results):
    # The matches as ranked cards with a score bar (best match first), then the full table.
    with card("Which homes match your search best?"):
        rank = next((i for i, r in enumerate(results, start=1) if r["property_id"] == STORY_HOME), None)
        result_cards(((f"{r['property_id']} · {r['address']}", match_detail(r), r["similarity"], r["property_type"]) for r in results),
                     "Search results", marked=rank if story_on() else None)
        best = results[0]
        text = f"Best match: **{best['property_id']} in {best['city']}**, {best['similarity']:.0%} similar"
        # The gap in whole points, from the rounded percentages that the page shows.
        gap = round(100 * best["similarity"]) - round(100 * results[1]["similarity"]) if len(results) > 1 else None
        if gap is None:
            text += "."
        elif gap == 0:
            text += f", level with {results[1]['property_id']}."
        else:
            text += f", {gap} point{'' if gap == 1 else 's'} ahead of the next."
        if story_on():
            text += (f" Home {STORY_HOME} from our story is number {rank}." if rank
                     else f" Home {STORY_HOME} from our story is not among these {len(results)} results.")
        insight(text)
        with st.expander("The same results as a table"):
            st.dataframe(results_table(results), hide_index=True, width="stretch")
        source("pgvector (vector_store.property_embeddings) with price and agent from agency_listings "
               "(Supabase). Match = similarity = 1 − cosine distance.")


def use_example(text):
    # An example button fills the search box and runs the search, as if typed and searched.
    st.session_state.query = text
    st.session_state.run_example = True


# --- Inputs ---
with card("What are you looking for?", feature=True):
    query = st.text_input("Describe the home in your own words", placeholder=EXAMPLE_QUERY, key="query")
    k = st.slider("Number of results", min_value=1, max_value=10, value=5)
    with st.container(horizontal=True, vertical_alignment="center"):
        search_clicked = st.button("Search", type="primary")
        for i, example in enumerate(EXAMPLES):
            st.button(example, key=f"example_{i}", on_click=use_example, args=(example,))
    st.caption("Local model all-MiniLM-L6-v2, 384 dimensions, cosine similarity, no external API")

# --- Search ---
# The Story mode switch restarts the page, so the results on screen are shown again (from the cache).
shown = st.session_state.get("results_for")
switched = shown is not None and shown[:2] == (query, k) and shown[2] != story_on()
if search_clicked or st.session_state.pop("run_example", False) or switched:
    if not query.strip():
        st.info("Type a description of the property you want, e.g. " f"“{EXAMPLE_QUERY}”.")
    else:
        try:
            model = get_model()
        except Exception as e:
            # The first load downloads the weights, so it can fail on the network or on memory.
            st.error(f"The search model could not be loaded ({type(e).__name__}). Try again shortly.")
            stop_page()
        try:
            with st.spinner("Searching..."):
                results = cached_search(query.strip(), k, model)
        except psycopg2.Error as e:
            # Database errors can contain the host name, so show only the error type.
            st.error(f"Database query failed ({type(e).__name__}). Try again shortly.")
        else:
            if not results:
                st.warning("No matching properties found. Have the descriptions been embedded?")
            else:
                show_results(results)
                st.session_state.results_for = (query, k, story_on())

next_page("Home.py", "Home", "Every home on the street has a story like this one.", lead="Back to")
