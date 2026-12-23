# Operational page (S1 Ammar, Week 2 Task 4).
# Reads the two operational PostgreSQL schemas live from Supabase and compares them:
# agency_listings (normalised, typed columns) and franchise_office (denormalised, raw TEXT fields).
# A toggle shows one schema or both side by side for the equivalent tables (property vs unit,
# agent vs realtor, viewing vs showing), with row counts, a caption on what differs, and the
# view agency_listings.v_listing_activity (sql/06_views.sql).
# Week 2 Task 7 adds the "Add a viewing" form, under the listings it changes: the only write on this
# page. It uses its own short-lived connection for one parameterized INSERT; every read stays read-only.
# The connection string comes from st.secrets only (SUPABASE_POOLER_URL) and is never shown.
import datetime as dt
import sys
from decimal import Decimal
from pathlib import Path

import pandas as pd
import psycopg2
import psycopg2.errors
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/, where the shared ui.py lives
from ui import (STORY_HOME, STORY_UNIT, apply_theme, card, count_label, insight, next_page,  # noqa: E402
                page_header, source, stat_strip, stop_page, story)
from visuals import record_pair  # noqa: E402

st.set_page_config(page_title="Operational", page_icon=":material/window:", layout="wide")
apply_theme()

AGENCY, FRANCHISE, BOTH = "agency_listings", "franchise_office", "Side by side"

page_header(
    "For office managers",
    "What do the two offices have on record?",
    "Live from two PostgreSQL schemas on Supabase: agency_listings is normalised with typed columns, "
    "franchise_office describes the same business with other names, other keys and raw TEXT. Values are shown "
    "exactly as stored; cleaning happens later, in the ETL. Results are cached for 60 seconds.",
)
story(2, f"The agency lists the flat as home {STORY_HOME}. The franchise lists the same flat as unit {STORY_UNIT}, in its own words.")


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
    stop_page()


@st.cache_resource
def get_connection():
    # One connection for the whole app, reused on every rerun: the session pooler allows only a
    # few connections. readonly=True makes PostgreSQL refuse any write on this connection (the
    # Add a viewing form opens its own connection for its single INSERT).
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

# The home of the story, held by both offices, with the first viewing of each (read-only).
SAME_HOME_SQL = f"""
    SELECT p.property_id, p.address, p.city, p.property_type, l.asking_price::text AS agency_price,
           a.full_name AS agency_agent, v.viewing_date::text AS viewing_date, v.offer_made::text AS agency_offer,
           u.unit_id, u.street_address, u.asking_price AS franchise_price, u.agent_name AS franchise_agent,
           s.shown_at, s.offer_made AS franchise_offer
    FROM agency_listings.property AS p
    JOIN agency_listings.listing AS l ON l.property_id = p.property_id
    JOIN agency_listings.agent AS a ON a.agent_id = l.agent_id
    JOIN LATERAL (SELECT viewing_date, offer_made FROM agency_listings.viewing
                  WHERE listing_id = l.listing_id ORDER BY viewing_id LIMIT 1) AS v ON TRUE
    CROSS JOIN franchise_office.unit AS u
    JOIN LATERAL (SELECT shown_at, offer_made FROM franchise_office.showing
                  WHERE unit_id = u.unit_id ORDER BY showing_id LIMIT 1) AS s ON TRUE
    WHERE p.property_id = {STORY_HOME} AND u.unit_id = {STORY_UNIT}
    LIMIT 1"""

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
    st.markdown(f"**{schema}.{table}** · {counts()[(schema, table)]} rows")
    st.dataframe(run_query(sql), hide_index=True, width="stretch", alt=f"{schema}.{table} rows")


def show_kpis():
    # The key numbers of both schemas, from the same row counts as the table below.
    n = counts()
    items = []
    for name, agency_table, franchise_table in (
            ("Homes", "property", "unit"), ("Agents", "agent", "realtor"), ("Viewings", "viewing", "showing")):
        a, f = n[(AGENCY, agency_table)], n[(FRANCHISE, franchise_table)]
        items.append({"label": name, "value": a + f, "note": f"{a} in {agency_table}, {f} in {franchise_table}"})
    items.append({"label": "Only in one schema", "value": f"{n[(AGENCY, 'listing')]} + {n[(FRANCHISE, 'prospect')]}",
                  "note": "agency listings + franchise prospects"})
    stat_strip(items)


def show_same_home():
    # One home that both offices hold, read live from both schemas and shown exactly as stored.
    df = run_query(SAME_HOME_SQL)
    if df.empty:
        st.info(f"Home {STORY_HOME} and unit {STORY_UNIT} are not in both schemas at the moment.")
        return
    r = df.iloc[0]
    record_pair(
        ("agency_listings", f"property {int(r['property_id'])}"), ("franchise_office", f"unit {int(r['unit_id'])}"),
        [("Address", r["address"], "property.address, TEXT", r["street_address"], "unit.street_address, TEXT"),
         ("Asking price", r["agency_price"], "listing.asking_price, NUMERIC", r["franchise_price"], "unit.asking_price, TEXT"),
         ("Agent", r["agency_agent"], "agent.full_name, reached by a foreign key", r["franchise_agent"],
          "unit.agent_name, TEXT with no key"),
         ("First viewing", r["viewing_date"], "viewing.viewing_date, TIMESTAMP", r["shown_at"], "showing.shown_at, TEXT"),
         ("Offer made", r["agency_offer"], "viewing.offer_made, BOOLEAN", r["franchise_offer"], "showing.offer_made, TEXT")])
    insight(f"Property {int(r['property_id'])} and unit {int(r['unit_id'])} are **one {str(r['property_type']).lower()} in "
            f"{r['city']}**. The agency stores typed values; the franchise stores text that the ETL has to clean.")
    source("Supabase, both schemas, read live. The warehouse matches the two records by their normalised address.")


def show_view():
    try:
        df = run_query(VIEW_SQL)
    except psycopg2.errors.UndefinedTable:
        st.info("The view is not created yet: run sql/06_views.sql in the Supabase SQL Editor.")
        return
    if df.empty:
        st.info("The view has no listings yet.")
        return
    # Most viewed first, with inline bars for viewings and offers on the same scale (display only:
    # the view and its SQL are unchanged).
    df = df.sort_values(["viewings", "offers", "listing_id"], ascending=[False, False, True])
    peak, low = int(df["viewings"].max()), int(df["viewings"].min())
    leaders, lows = int((df["viewings"] == peak).sum()), int((df["viewings"] == low).sum())
    bar = dict(format="%d", min_value=0, max_value=max(peak, 1), color="gray")
    first = [c for c in ("listing_id", "property_id", "address", "viewings", "offers") if c in df.columns]
    st.dataframe(df, hide_index=True, width="stretch", alt="Listing activity view",
                 column_order=first + [c for c in df.columns if c not in first],  # the bars in view
                 column_config={"viewings": st.column_config.ProgressColumn("viewings", **bar),
                                "offers": st.column_config.ProgressColumn("offers", **bar)})
    lead = (f"**{leaders} listings** lead with {count_label(peak, 'viewing')} each" if leaders > 1
            else f"**Listing {int(df['listing_id'].iloc[0])}** leads with {count_label(peak, 'viewing')}")
    insight(f"{lead}; {lows} of {len(df)} have {count_label(low, 'viewing')}. In total "
            f"{count_label(int(df['viewings'].sum()), 'viewing')} and {count_label(int(df['offers'].sum()), 'offer')}.")
    source("Supabase view agency_listings.v_listing_activity (sql/06_views.sql): listing, property and "
           "agent, with each listing's viewings and offers; a LEFT JOIN keeps listings without viewings.")


# --- Page ----------------------------------------------------------------------------------

# Refresh comes first, so it clears the cache before any section reads.
if st.button("Refresh"):
    run_query.clear()  # forget cached results, so every section reads Supabase again

with card("How do the two offices write down the same home?", feature=True):
    run_section(show_same_home)

run_section(show_kpis)

with card("Which listings get the most viewings?"):
    run_section(show_view)


# --- Add a viewing (Week 2 Task 7, stretch) ------------------------------------------------
# The "simulated new transaction" that Sync now copies to Databricks. This is the only write on
# this page, and it is kept narrow on purpose:
# - the cached read connection above stays readonly=True; each submit opens its own connection,
#   runs one READ WRITE transaction (COMMIT if every step works, ROLLBACK on any error) and
#   closes it;
# - the transaction can only INSERT one row into agency_listings.viewing, with every value bound
#   as a parameter (%s), never formatted into the SQL text;
# - the input is validated here first, and the table's CHECK constraints and foreign key still
#   apply in the database;
# - it uses the same database role as the rest of the page: no grant, RLS or role was changed.
# viewing_id has no default in sql/01, so the next ID is max + 1, taken under a transaction-level
# advisory lock so two submits from the app cannot pick the same ID.

BAHRAIN = dt.timezone(dt.timedelta(hours=3), "Bahrain")  # UTC+3 all year, no daylight saving
MAX_BUYER_LENGTH = 80
MAX_DURATION_MINUTES = 600
MAX_PRICE = 99_999_999.99  # fits offered_price NUMERIC(12,2)
ADD_VIEWING_LOCK = (8417, 7)  # pg_advisory_xact_lock key: IT8417, Week 2 Task 7

LISTINGS_SQL = """
    SELECT l.listing_id, l.property_id, p.address, p.city, l.agent_id, a.full_name AS agent_name,
           l.status, l.asking_price, l.listed_at
    FROM agency_listings.listing AS l
    JOIN agency_listings.property AS p ON p.property_id = l.property_id
    JOIN agency_listings.agent AS a ON a.agent_id = l.agent_id
    ORDER BY p.address, p.property_id, (l.status = 'Active') DESC, l.listed_at DESC, l.listing_id DESC"""

LISTING_MATCH_SQL = """
    SELECT 1 FROM agency_listings.listing
    WHERE listing_id = %s AND property_id = %s AND agent_id = %s"""

DUPLICATE_SQL = """
    SELECT viewing_id FROM agency_listings.viewing
    WHERE listing_id = %s AND viewing_date = %s AND lower(btrim(buyer_name)) = lower(%s)
    LIMIT 1"""

VIEWING_COUNT_SQL = "SELECT count(*) FROM agency_listings.viewing"

# Saved as Completed: the form records a viewing that took place (duration and offer are known).
# staff_comment and internal_followup_code stay NULL.
INSERT_VIEWING_SQL = """
    INSERT INTO agency_listings.viewing
        (viewing_id, listing_id, buyer_name, viewing_date, duration_minutes, offer_made,
         offered_price, viewing_status)
    SELECT coalesce(max(viewing_id), 0) + 1, %s, %s, %s, %s, %s, %s, 'Completed'
    FROM agency_listings.viewing
    RETURNING viewing_id, listing_id, viewing_date, duration_minutes, offer_made, offered_price,
              viewing_status"""

# Friendly text for the table's CHECK constraints (sql/01_agency_listings.sql), in case a value
# gets past the form's own checks.
CONSTRAINT_MESSAGES = {
    "viewing_buyer_nonblank": "Enter the buyer's name.",
    "viewing_duration_positive": "Duration must be above 0 minutes.",
    "viewing_offer_price_positive": "The offered price must be above 0.",
    "viewing_offer_consistent": "An offered price is only allowed when an offer was made.",
    "viewing_status_valid": "The viewing status is not allowed.",
}


class ViewingRejected(Exception):
    """The viewing was refused for a reason that is safe to show as it is."""


def as_date(value):
    return pd.Timestamp(value).date() if value is not None else None


def validate_viewing(buyer, when, listed_at, duration, offer_made, price, now):
    # Returns a list of messages; an empty list means the input is valid.
    errors = []
    if not buyer:
        errors.append("Enter the buyer's name.")
    elif len(buyer) > MAX_BUYER_LENGTH:
        errors.append(f"The buyer's name can be at most {MAX_BUYER_LENGTH} characters.")
    if duration is None or duration <= 0:
        errors.append("Duration must be above 0 minutes.")
    elif duration > MAX_DURATION_MINUTES:
        errors.append(f"Duration can be at most {MAX_DURATION_MINUTES} minutes.")
    if price is not None and not offer_made:
        errors.append("An offered price is only allowed when an offer was made: "
                      "clear the price or tick Offer made.")
    elif offer_made and price is None:
        errors.append("Enter the offered price, or untick Offer made.")
    elif price is not None and price <= 0:
        errors.append("The offered price must be above 0.")
    if when > now:
        errors.append("The viewing cannot be in the future: the form records viewings that "
                      "took place (saved as Completed).")
    if listed_at is not None and when.date() < listed_at:
        errors.append(f"The viewing cannot be before the listing date ({listed_at:%d %b %Y}).")
    return errors


def add_viewing(listing_id, property_id, agent_id, buyer, when, duration, offer_made, price):
    # One transaction on a connection of its own: COMMIT if every step works, ROLLBACK on any
    # error, then close. Returns (the new row as a dict, count before, count after).
    conn = psycopg2.connect(URL, sslmode="require", connect_timeout=10)
    try:
        conn.set_session(readonly=False, autocommit=False)  # BEGIN READ WRITE, this connection only
        with conn, conn.cursor() as cur:
            cur.execute("SET LOCAL statement_timeout = '10s'")
            cur.execute("SET LOCAL lock_timeout = '5s'")
            cur.execute("SELECT pg_advisory_xact_lock(%s, %s)", ADD_VIEWING_LOCK)
            cur.execute(LISTING_MATCH_SQL, (listing_id, property_id, agent_id))
            if cur.fetchone() is None:
                raise ViewingRejected("That listing no longer matches the chosen property and agent. "
                                      "Press Refresh and choose again. Nothing was added.")
            cur.execute(DUPLICATE_SQL, (listing_id, when, buyer))
            duplicate = cur.fetchone()
            if duplicate:
                raise ViewingRejected(f"This viewing already exists (viewing {duplicate[0]}: same "
                                      "listing, buyer, date and time). Nothing was added.")
            cur.execute(VIEWING_COUNT_SQL)
            before = cur.fetchone()[0]
            cur.execute(INSERT_VIEWING_SQL, (listing_id, buyer, when, duration, offer_made, price))
            columns = [col.name for col in cur.description]
            row = dict(zip(columns, cur.fetchone()))
            cur.execute(VIEWING_COUNT_SQL)
            after = cur.fetchone()[0]
    finally:
        conn.close()
    return row, before, after


def write_error_message(e):
    # Only fixed text, a constraint name or the error type is shown: driver messages can contain
    # the host or user name.
    errors = psycopg2.errors
    if isinstance(e, ViewingRejected):
        return str(e)
    if isinstance(e, errors.CheckViolation):
        return (CONSTRAINT_MESSAGES.get(e.diag.constraint_name, "A CHECK constraint rejected the values.")
                + " Nothing was added.")
    if isinstance(e, errors.ForeignKeyViolation):
        return "The chosen listing no longer exists. Press Refresh and choose again. Nothing was added."
    if isinstance(e, errors.UniqueViolation):
        return "Another viewing was saved at the same moment. Nothing was added; submit again."
    if isinstance(e, (errors.InsufficientPrivilege, errors.ReadOnlySqlTransaction)):
        return "The app's database role is not allowed to add viewings. Nothing was added."
    if isinstance(e, (errors.QueryCanceled, errors.LockNotAvailable)):
        return "Supabase is busy. Nothing was added; submit again in a moment."
    if isinstance(e, psycopg2.OperationalError):
        return "Could not reach Supabase. Press Refresh to check whether the viewing was added."
    return f"Could not add the viewing ({type(e).__name__}). Nothing was added."


def show_add_viewing():
    added = st.session_state.pop("added_viewing", None)
    if added:
        st.success(f"Viewing {added['row']['viewing_id']} added. agency_listings.viewing now has "
                   f"{added['after']} rows (was {added['before']}).")
        st.dataframe(pd.DataFrame([added["row"]]), hide_index=True, width="stretch",
                     alt="The viewing that was just added")

    listings = run_query(LISTINGS_SQL)
    if listings.empty:
        st.info("There are no listings to add a viewing to.")
        return

    # Property and agent dropdowns sit outside the form, so the agent list follows the property.
    properties = listings.drop_duplicates("property_id")
    property_labels = {int(r.property_id): f"{r.address}, {r.city}" for r in properties.itertuples()}
    left, right = st.columns(2)
    property_id = left.selectbox("Property", list(property_labels), format_func=property_labels.get,
                                 key="add_viewing_property")
    choices = listings[listings["property_id"] == property_id].drop_duplicates("agent_id")
    agent_labels = {int(r.agent_id): r.agent_name for r in choices.itertuples()}
    agent_id = right.selectbox("Agent", list(agent_labels), format_func=agent_labels.get,
                               key=f"add_viewing_agent_{property_id}",
                               help="Only agents with a listing for this property.")
    listing = choices[choices["agent_id"] == agent_id].iloc[0]  # Active and newest first
    listing_id = int(listing["listing_id"])
    listed_at = as_date(listing["listed_at"])
    st.caption(f"Listing {listing_id} · {listing['status']} · asking {float(listing['asking_price']):,.0f} BHD"
               f" · listed {listed_at:%d %b %Y}")

    # Defaults: today in Bahrain, the current time rounded down to 15 minutes. The widgets have
    # keys, so these moving defaults never reset what the user typed.
    now = dt.datetime.now(BAHRAIN).replace(tzinfo=None, second=0, microsecond=0)
    with st.form("add_viewing"):
        buyer = st.text_input("Buyer name", max_chars=MAX_BUYER_LENGTH, key="add_viewing_buyer",
                              help="Stored in the database; buyer names are not shown on this page.")
        c1, c2, c3 = st.columns(3)
        day = c1.date_input("Date", value=now.date(), max_value=now.date(), format="DD/MM/YYYY",
                            key="add_viewing_date")
        at = c2.time_input("Time", value=dt.time(now.hour, now.minute // 15 * 15),
                           step=dt.timedelta(minutes=15), key="add_viewing_time")
        duration = c3.number_input("Duration (minutes)", value=30, step=5,
                                   max_value=MAX_DURATION_MINUTES, key="add_viewing_duration",
                                   help="Must be above 0.")
        offer_made = st.checkbox("Offer made", key="add_viewing_offer")
        price = st.number_input("Offered price (BHD)", value=None, min_value=0.0, max_value=MAX_PRICE,
                                step=1000.0, format="%.2f", key="add_viewing_price",
                                placeholder="Only when an offer was made")
        submitted = st.form_submit_button("Add viewing", type="primary")
    if not submitted:
        return

    buyer = " ".join(buyer.split())  # trim and collapse spaces
    when = dt.datetime.combine(day, at)
    errors = validate_viewing(buyer, when, listed_at, duration, offer_made, price, now)
    if errors:
        st.error("The viewing was not added:\n\n" + "\n".join(f"- {e}" for e in errors))
        return
    offered = Decimal(f"{price:.2f}") if price is not None else None
    try:
        with st.spinner("Saving the viewing..."):
            row, before, after = add_viewing(listing_id, int(property_id), int(agent_id), buyer, when,
                                             int(duration), bool(offer_made), offered)
    except Exception as e:
        st.error(write_error_message(e))
        return
    run_query.clear()  # every section above reads Supabase again and shows the new row
    st.session_state["added_viewing"] = {"row": row, "before": before, "after": after}
    st.rerun()


with card("Did a viewing just take place? Add it here"):
    st.caption(
        "Records one completed viewing in agency_listings.viewing: the only write on this page, a "
        "single parameterized INSERT on a separate connection. Duration must be above 0, and a price "
        "is allowed only when an offer was made. Sync now (Warehouse page) copies new viewings to "
        "Databricks."
    )
    run_section(show_add_viewing)


# --- The two schemas, table by table --------------------------------------------------------

# The toggle controls the two sections below it.
choice = st.segmented_control("Schema to compare", [AGENCY, FRANCHISE, BOTH], default=BOTH, required=True,
                              help="Show one operational schema, or both next to each other.")
schemas = [AGENCY, FRANCHISE] if choice == BOTH else [choice]

with card("How many rows does each schema hold?"):
    run_section(show_counts, schemas)
    source("Supabase, row counts of the eight operational tables.")

with card("Which tables hold the same business data?"):
    for tab, pair in zip(st.tabs([p["tab"] for p in PAIRS]), PAIRS):
        with tab:
            st.caption(pair["differs"])
            for column, schema in zip(st.columns(len(schemas)), schemas):
                with column:
                    run_section(show_table, schema, *pair[schema])

next_page("pages/2_Data_Quality.py", "Data Quality", "How do two records become one clean home?")
