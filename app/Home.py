# Entry page of the Streamlit app. Teammates add further pages under app/pages/.
# Shows a live connection check for each database (Supabase now; Databricks, Atlas later).
import os
from pathlib import Path

import psycopg2
import streamlit as st
from dotenv import load_dotenv

st.set_page_config(page_title="IT8417 Real Estate")

st.title("IT8417 Real Estate Integration Dashboard")
st.write("Skeleton app. Live database checks will appear here.")


def get_secret(name):
    # Streamlit Cloud: app settings → Secrets. Locally: .streamlit/secrets.toml or the repo-root .env.
    # Both files are git-ignored, so no secret is ever committed.
    try:
        if name in st.secrets:
            return st.secrets[name]
    except Exception:  # no secrets.toml at all
        pass
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    return os.getenv(name)


@st.cache_data(ttl=60, show_spinner=False)
def check_supabase(url):
    # Open a short connection through the session pooler and ask for the server version.
    # Cached for 60 s so every rerun of the page doesn't open a new connection.
    conn = psycopg2.connect(url, sslmode="require", connect_timeout=10)
    try:
        with conn.cursor() as cur:
            cur.execute("SHOW server_version")
            return cur.fetchone()[0]
    finally:
        conn.close()


st.subheader("Connection checks")

supabase_url = get_secret("SUPABASE_POOLER_URL")
if not supabase_url:
    st.warning("Supabase: SUPABASE_POOLER_URL is not set in secrets.")
else:
    try:
        with st.spinner("Checking Supabase..."):
            version = check_supabase(supabase_url)
        st.success(f"Supabase: connected (PostgreSQL {version})")
    except psycopg2.Error as e:
        # The error text names the host and user, never the password.
        st.error(f"Supabase: connection failed ({type(e).__name__}: {str(e).strip()})")
