import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import streamlit as st
import psycopg2
from pymongo import MongoClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/, where the shared ui.py lives
from ui import apply_theme  # noqa: E402  (import after the path is set)

st.set_page_config(page_title="Buyer Interest", page_icon="🏠", layout="wide")
apply_theme()

st.title("🏠 Buyer Interest Dashboard")
st.write("Property details from PostgreSQL and buyer interest from MongoDB.")

# Secure connections using Streamlit secrets
try:
    postgres_url = st.secrets["SUPABASE_POOLER_URL"]
    mongo_uri = st.secrets["MONGODB_URI"]
except Exception:
    st.error("Database secrets are not configured.")
    st.stop()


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
  
