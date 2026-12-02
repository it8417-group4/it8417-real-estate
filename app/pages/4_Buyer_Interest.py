import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import altair as alt
import pandas as pd
import streamlit as st
import psycopg2
from pymongo import MongoClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/, where the shared ui.py lives
from ui import (apply_theme, card, chart_layout, count_label, highlight, page_header,  # noqa: E402
                short_home, value_labels)

st.set_page_config(page_title="Buyer Interest", page_icon="🏠", layout="wide")
apply_theme()

page_header("Buyer interest", "Which homes do buyers love?")
st.caption("Property details from PostgreSQL and buyer interest from MongoDB.")

# Secure connections using Streamlit secrets
try:
    postgres_url = st.secrets["SUPABASE_POOLER_URL"]
    mongo_uri = st.secrets["MONGODB_URI"]
except Exception:
    st.error("Database secrets are not configured.")
    st.stop()


# OVERVIEW: favourites, comments and ratings for every property (MongoDB, read only).
# Cached for 60 s, with its own error message, so the rest of the page still loads
# if Atlas is asleep. The property panel below reads MongoDB live, as before.
def valid_rating(comment):
    # Same rule as the property panel: a number from 1 to 5.
    rating = comment.get("rating")
    return isinstance(rating, (int, float)) and not isinstance(rating, bool) and 1 <= rating <= 5


@st.cache_data(ttl=60, show_spinner=False)
def load_interest():
    with MongoClient(mongo_uri, serverSelectionTimeoutMS=10000) as client:
        docs = list(client["real_estate"]["property_interest"].find(
            {}, {"address": 1, "favorites": 1, "buyer_comments.rating": 1}
        ))
    rows = []
    for doc in docs:
        comments = doc.get("buyer_comments") or []
        ratings = [c["rating"] for c in comments if valid_rating(c)]
        rows.append({
            "property_id": doc["_id"],
            "home": short_home(doc["_id"], doc.get("address")),
            "address": doc.get("address", ""),
            "favourites": int(doc.get("favorites") or 0),
            "comments": len(comments),
            "ratings": len(ratings),
            # Average over rated comments only; None when there are none (never 0/5).
            "avg_rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
        })
    df = pd.DataFrame(rows, columns=["property_id", "home", "address", "favourites", "comments", "ratings",
                                     "avg_rating"])
    # Only homes with at least one favourite or comment.
    return df[(df["favourites"] > 0) | (df["comments"] > 0)].reset_index(drop=True)


def show_most_loved(df):
    df = df.sort_values(["favourites", "comments", "property_id"], ascending=[False, False, True])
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


def show_top_rated(df):
    rated = df["avg_rating"].notna()
    df = df.assign(
        avg=df["avg_rating"].fillna(0),
        label=df.apply(lambda r: f"{r.avg_rating:.1f} / 5 · {count_label(r.ratings, 'rating')}"
                       if r.ratings else "No ratings", axis=1),
        _rated=rated.map({True: 0, False: 1}),
    ).sort_values(["_rated", "avg_rating", "ratings", "property_id"], ascending=[True, False, False, True])
    order = df["home"].tolist()
    base = alt.Chart(df).encode(y=alt.Y("home:N", title="Property", sort=order, axis=alt.Axis(labelLimit=260)))
    # Bars only for rated homes; unrated homes get the "No ratings" label and no bar.
    bars = base.transform_filter("isValid(datum.avg_rating)").mark_bar().encode(
        x=alt.X("avg_rating:Q", title="Average rating (1–5)", scale=alt.Scale(domain=[0, 5])),
        tooltip=[alt.Tooltip("address:N", title="Address"), alt.Tooltip("avg_rating:Q", title="Average", format=".1f"),
                 alt.Tooltip("ratings:Q", title="Ratings")],
    )
    labels = value_labels(base, align="left", dx=4).encode(x="avg:Q", text="label:N")
    top = order[0] if rated.any() else None
    chart = (highlight(bars, "home", top) + labels).properties(padding={"right": 130}, height={"step": 28})  # room for the labels
    st.altair_chart(chart_layout(chart))


left, right = st.columns(2)
try:
    with st.spinner("Reading buyer interest from MongoDB..."):
        interest = load_interest()
    interest_error = None
except Exception as error:
    interest, interest_error = None, type(error).__name__
with left:
    with card("Which homes are most loved?"):
        if interest_error:
            st.error(f"MongoDB could not be read ({interest_error}). Try again in a minute.")
        elif interest.empty:
            st.info("No favourites or comments yet.")
        else:
            show_most_loved(interest)
            st.caption("Favourites per home, with the number of comments. Only homes with at least "
                       "one favourite or comment. Updated every minute.")
with right:
    with card("Which homes do buyers rate highest?"):
        if interest_error:
            st.error(f"MongoDB could not be read ({interest_error}). Try again in a minute.")
        elif interest.empty:
            st.info("No favourites or comments yet.")
        else:
            show_top_rated(interest)
            st.caption("Average over rated comments only (1–5), with the number of ratings. "
                       "Homes without a rating show \"No ratings\".")


# STEP 1: Read properties and prices from PostgreSQL
def get_properties():
    conn = psycopg2.connect(
        postgres_url,
        sslmode="require",
        connect_timeout=8
    )

    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    p.property_id,
                    p.address,
                    p.city,
                    l.asking_price
                FROM agency_listings.property AS p
                LEFT JOIN LATERAL (
                    SELECT asking_price
                    FROM agency_listings.listing AS l
                    WHERE l.property_id = p.property_id
                    ORDER BY
                        CASE WHEN l.status = 'Active' THEN 0 ELSE 1 END,
                        l.listed_at DESC NULLS LAST,
                        l.listing_id DESC
                    LIMIT 1
                ) AS l ON TRUE
                ORDER BY p.property_id
            """)

            return cursor.fetchall()
    finally:
        conn.close()


# STEP 2: Load property choices
try:
    properties = get_properties()
except Exception as error:
    st.error(f"PostgreSQL connection failed: {type(error).__name__}")
    st.stop()

if not properties:
    st.warning("No properties found in PostgreSQL.")
    st.stop()

selected = st.selectbox(
    "Select a property",
    properties,
    format_func=lambda p: f"{p[0]} - {p[1]}"
)

property_id, address, city, price = selected

# STEP 3: Display PostgreSQL data
st.subheader("Property Information")
st.caption("Source: Supabase PostgreSQL")

st.write("**Property ID:**", property_id)
st.write("**Address:**", address)
st.write("**City:**", city)

if price is not None:
    st.metric("Asking Price", f"BHD {price:,.2f}")
else:
    st.info("No listing price available.")


# STEP 4: Read buyer interest from MongoDB
try:
    with MongoClient(
        mongo_uri,
        serverSelectionTimeoutMS=10000
    ) as client:
        collection = client["real_estate"]["property_interest"]
        mongo_property = collection.find_one({"_id": property_id})

except Exception as error:
    st.error(f"MongoDB connection failed: {type(error).__name__}")
    st.stop()


# STEP 5: Display MongoDB data
st.divider()
st.subheader("Buyer Interest")
st.caption("Source: MongoDB Atlas")

if mongo_property is None:
    st.warning("This property is not found in MongoDB.")
    st.stop()

comments = mongo_property.get("buyer_comments", [])
favorites = mongo_property.get("favorites", 0)

ratings = [
    comment["rating"]
    for comment in comments
    if isinstance(comment.get("rating"), (int, float))
    and 1 <= comment["rating"] <= 5
]

average_rating = sum(ratings) / len(ratings) if ratings else 0

col1, col2, col3 = st.columns(3)

col1.metric("Favorites", favorites)
col2.metric("Comments", len(comments))
col3.metric(
    "Average Rating",
    f"{average_rating:.1f} / 5" if ratings else "No ratings"
)

st.subheader("Buyer Comments")

if comments:
    for comment in comments:
        st.write("**Buyer:**", comment.get("buyer", "Unknown"))
        st.write("**Comment:**", comment.get("text", ""))
        st.write("**Rating:**", comment.get("rating", "N/A"))
        st.divider()
else:
    st.info("No buyer comments yet.")

# STEP 6: Add to Favorites
st.subheader("Favorite This Property")

if st.button("❤️ Add to Favorites", key=f"favorite_{property_id}"):
    try:
        with MongoClient(
            mongo_uri,
            serverSelectionTimeoutMS=10000
        ) as client:
            collection = client["real_estate"]["property_interest"]

            result = collection.update_one(
                {"_id": property_id},
                {"$inc": {"favorites": 1}}
            )

        if result.modified_count == 1:
            st.rerun()
        else:
            st.warning("Property was not updated.")

    except Exception as error:
        st.error(f"Failed to add favorite: {type(error).__name__}")

# STEP 7: Add a buyer comment
st.divider()
st.subheader("Add Buyer Comment")

with st.form(key=f"comment_form_{property_id}"):
    buyer_name = st.text_input("Buyer Name")
    comment_text = st.text_area("Your Comment")
    rating = st.slider("Rating", min_value=1, max_value=5, value=5)

    submitted = st.form_submit_button("Submit Comment")

if submitted:
    if not buyer_name.strip() or not comment_text.strip():
        st.warning("Please enter your name and comment.")
    else:
        try:
            with MongoClient(
                mongo_uri,
                serverSelectionTimeoutMS=10000
            ) as client:
                collection = client["real_estate"]["property_interest"]

                result = collection.update_one(
                    {"_id": property_id},
                    {
                        "$push": {
                            "buyer_comments": {
                                "comment_id": str(uuid4()),
                                "buyer": buyer_name.strip(),
                                "text": comment_text.strip(),
                                "rating": rating,
                                "created_at": datetime.now(timezone.utc)
                            }
                        }
                    }
                )

            if result.modified_count == 1:
                st.rerun()
            else:
                st.warning("Property not found.")

        except Exception as error:
            st.error(f"Failed to save comment: {type(error).__name__}")
  
