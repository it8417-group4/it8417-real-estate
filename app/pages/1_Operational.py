# Operational page (S1 Ammar, Week 2 Task 4).
# Reads the two operational PostgreSQL schemas live from Supabase and compares them:
# agency_listings (normalised, typed columns) and franchise_office (denormalised, raw TEXT fields).
# A toggle shows one schema or both side by side for the equivalent tables (property vs unit,
# agent vs realtor, viewing vs showing), with row counts, a caption on what differs, and the
# view agency_listings.v_listing_activity (sql/06_views.sql).
# The connection string comes from st.secrets only (SUPABASE_POOLER_URL) and is never shown.
import pandas as pd
import psycopg2
import psycopg2.errors
import streamlit as st

st.set_page_config(page_title="Operational", layout="wide")

AGENCY, FRANCHISE, BOTH = "agency_listings", "franchise_office", "Side by side"

st.title("Operational PostgreSQL")
st.caption(
    "Live data from the two operational schemas on Supabase. agency_listings is the normalised "
    "design with typed columns; franchise_office models the same business with different names, "
    "keys and raw TEXT fields. Values are shown exactly as stored (cleaning happens in the ETL "
    "staging layer). Results are cached for 60 seconds."
)


# --- Secrets and connection ----------------------------------------------------------------

def secret(name):
    # Same helper as app/Home.py: returns None if the key is missing or still a "<placeholder>"
    # from .streamlit/secrets.toml.example, so the page can say "not configured" instead.
    try:
        value = st.secrets[name]
    except Exception:  # no secrets file or missing key
        return None
    if not value or str(value).startswith("<"):
        return None
    return value


URL = secret("SUPABASE_POOLER_URL")
if not URL:
    st.warning("Supabase is not configured: set SUPABASE_POOLER_URL in the Streamlit secrets.")
    st.stop()


@st.cache_resource
def get_connection():
    # One connection for the whole app, reused on every rerun: the session pooler allows only a
    # few connections. readonly=True makes PostgreSQL refuse any write from this page.
    conn = psycopg2.connect(URL, sslmode="require", connect_timeout=10)
    conn.set_session(readonly=True, autocommit=True)
    return conn


def fetch(sql):
    # Run one query on the shared connection and return the rows as a DataFrame.
    with get_connection().cursor() as cur:
        cur.execute(sql)
        columns = [col.name for col in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=columns)


@st.cache_data(ttl=60, show_spinner=False)
def run_query(sql):
    # Cached for 60 s per SQL text, so reruns (every click) do not query Supabase again.
    # Errors are never cached. If the pooler dropped the idle connection, reconnect once.
    try:
        return fetch(sql)
    except (psycopg2.OperationalError, psycopg2.InterfaceError):
        get_connection.clear()
        return fetch(sql)


def run_section(show_fn, *args):
    # One failing query shows an error box instead of breaking the page. Only the error TYPE is
    # shown, because driver messages can contain the host or user name.
    try:
        show_fn(*args)
    except Exception as e:
        st.error(f"Could not read from Supabase ({type(e).__name__}). Try Refresh in a minute.")


# --- What to show --------------------------------------------------------------------------
# Each pair is the same business entity in the two schemas. Only business columns are selected:
# emails, phone numbers, licences, buyer/prospect names and internal notes stay in the database.

PAIRS = [
    {
        "tab": "Property vs unit",
        AGENCY: ("property", """
            SELECT property_id, address, city, property_type, bedrooms, area_sqm, construction_year
            FROM agency_listings.property ORDER BY property_id"""),
        FRANCHISE: ("unit", """
            SELECT unit_id, street_address, city, property_type, bedrooms, area_sqm,
                   asking_price, agent_name, unit_status
            FROM franchise_office.unit ORDER BY unit_id"""),
        "differs": (
            "**Names:** property_id, address vs unit_id, street_address. "
            "**Keys and normalisation:** agency_listings keeps price and agent out of property: they "
            "live in listing (foreign keys property_id → property and agent_id → agent). "
            "franchise_office.unit is denormalised: asking_price sits in the unit row as TEXT in mixed "
            "formats (e.g. '210K', 'BHD 180000') and the agent is a free-text agent_name with no "
            "foreign key to realtor. The same building can exist in both schemas under different IDs "
            "(e.g. 1001 and 2001)."
        ),
    },
    {
        "tab": "Agent vs realtor",
        AGENCY: ("agent", """
            SELECT agent_id, full_name, office_code
            FROM agency_listings.agent ORDER BY agent_id"""),
        FRANCHISE: ("realtor", """
            SELECT realtor_id, realtor_name, branch_name
            FROM franchise_office.realtor ORDER BY realtor_id"""),
        "differs": (
            "**Names:** agent_id, full_name, office_code vs realtor_id, realtor_name, branch_name. "
            "**Keys:** listing.agent_id is a foreign key to agent, so every listing has a real agent. "
            "No table references realtor (units name their agent in text), so franchise_office "
            "cannot enforce that an agent exists. Email, phone, licence and internal notes are not shown."
        ),
    },
    {
        "tab": "Viewing vs showing",
        AGENCY: ("viewing", """
            SELECT viewing_id, listing_id, viewing_date, duration_minutes, offer_made,
                   offered_price, viewing_status
            FROM agency_listings.viewing ORDER BY viewing_id"""),
        FRANCHISE: ("showing", """
            SELECT showing_id, unit_id, prospect_id, shown_at, duration_minutes, offer_made,
                   price_at_viewing, showing_status
            FROM franchise_office.showing ORDER BY showing_id"""),
        "differs": (
            "**Names:** viewing_date, offered_price vs shown_at, price_at_viewing. "
            "**Keys:** a viewing belongs to a listing (foreign key listing_id → listing → property); "
            "a showing points straight at a unit (unit_id) and optionally a prospect (prospect_id). "
            "**Types:** viewing_date is a TIMESTAMP and offer_made a BOOLEAN, with CHECKs (duration "
            "above 0, an offer price only with an offer). In showing, shown_at and offer_made are TEXT "
            "in mixed formats ('Y', 'no', '1', dd/mm/yyyy...) and duration has no CHECK, so negative "
            "durations appear. Buyer and prospect names and staff notes are not shown."
        ),
    },
]

# Row counts for all eight tables in one round trip. listing exists only in agency_listings and
# prospect only in franchise_office: that is the normalisation difference in table form.
COUNTS_SQL = """
    SELECT 'agency_listings' AS schema_name, 'property' AS table_name, count(*) AS row_count FROM agency_listings.property
    UNION ALL SELECT 'agency_listings', 'agent', count(*) FROM agency_listings.agent
    UNION ALL SELECT 'agency_listings', 'viewing', count(*) FROM agency_listings.viewing
    UNION ALL SELECT 'agency_listings', 'listing', count(*) FROM agency_listings.listing
    UNION ALL SELECT 'franchise_office', 'unit', count(*) FROM franchise_office.unit
    UNION ALL SELECT 'franchise_office', 'realtor', count(*) FROM franchise_office.realtor
    UNION ALL SELECT 'franchise_office', 'showing', count(*) FROM franchise_office.showing
    UNION ALL SELECT 'franchise_office', 'prospect', count(*) FROM franchise_office.prospect"""

ENTITIES = [  # (entity, agency_listings table, franchise_office table); None = no equivalent
    ("Property", "property", "unit"),
    ("Agent", "agent", "realtor"),
    ("Viewing", "viewing", "showing"),
    ("Listing (price + agent per property)", "listing", None),
    ("Prospect (buyer)", None, "prospect"),
]

VIEW_SQL = "SELECT * FROM agency_listings.v_listing_activity ORDER BY listing_id"


# --- Sections ------------------------------------------------------------------------------

def counts():
    df = run_query(COUNTS_SQL)
    return {(r.schema_name, r.table_name): int(r.row_count) for r in df.itertuples()}


def show_counts(schemas):
    n = counts()
    rows = []
    for entity, agency_table, franchise_table in ENTITIES:
        row = {"entity": entity}
        for schema, table in ((AGENCY, agency_table), (FRANCHISE, franchise_table)):
            if schema in schemas:
                row[schema] = f"{table}: {n[(schema, table)]}" if table else "— (no equivalent table)"
        rows.append(row)
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 alt="Row counts of the equivalent tables")


def show_table(schema, table, sql):
    st.metric(f"{schema}.{table}", f"{counts()[(schema, table)]} rows")
    st.dataframe(run_query(sql), hide_index=True, width="stretch", alt=f"{schema}.{table} rows")


def show_view():
    try:
        df = run_query(VIEW_SQL)
    except psycopg2.errors.UndefinedTable:
        st.info("The view is not created yet: run sql/06_views.sql in the Supabase SQL Editor.")
        return
    st.caption(
        f"{len(df)} listings · {int(df['viewings'].sum())} viewings · {int(df['offers'].sum())} offers. "
        "Joins listing, property and agent, and counts each listing's viewings and offers "
        "(a LEFT JOIN keeps listings without viewings)."
    )
    st.dataframe(df, hide_index=True, width="stretch", alt="Listing activity view")


# --- Page ----------------------------------------------------------------------------------

if st.button("Refresh"):
    run_query.clear()  # forget cached results, so every section reads Supabase again

choice = st.segmented_control("Schema", [AGENCY, FRANCHISE, BOTH], default=AGENCY, required=True,
                               help="Show one operational schema, or both next to each other.")
schemas = [AGENCY, FRANCHISE] if choice == BOTH else [choice]

st.subheader("Row counts")
run_section(show_counts, schemas)

st.subheader("Equivalent tables")
for tab, pair in zip(st.tabs([p["tab"] for p in PAIRS]), PAIRS):
    with tab:
        st.caption(pair["differs"])
        for column, schema in zip(st.columns(len(schemas)), schemas):
            with column:
                run_section(show_table, schema, *pair[schema])

st.subheader("View: agency_listings.v_listing_activity")
run_section(show_view)
