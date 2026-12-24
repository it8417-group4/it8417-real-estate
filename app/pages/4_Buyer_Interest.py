import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import pandas as pd
import streamlit as st
import psycopg2
from pymongo import MongoClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # app/, where the shared ui.py lives
from interest_queries import inspection_reports, most_favourited  # noqa: E402
from ui import (STORY_HOME, apply_theme, card, count_label, insight, label, next_page,  # noqa: E402
                page_header, ranked_list, short_home, source, stat_strip, stop_page, story)
from visuals import quotes  # noqa: E402

st.set_page_config(page_title="Buyer Interest", page_icon=":material/window:", layout="wide")
apply_theme()

page_header("For home buyers", "Which homes do buyers love?",
            "The facts of each home come from PostgreSQL; the favourites, comments and ratings are what buyers added in MongoDB.")
story_place = story(5, "The numbers say how often this home was viewed. Here is what buyers think of it.")

# Secure connections using Streamlit secrets
try:
    postgres_url = st.secrets["SUPABASE_POOLER_URL"]
    mongo_uri = st.secrets["MONGODB_URI"]
except Exception:
    st.error("Database secrets are not configured.")
    stop_page()


@st.cache_resource(show_spinner=False)
def mongo_database():
    # One MongoDB client for the whole app: PyMongo keeps its connections open and can be shared, so a
    # click does not wait for a new connection to Atlas.
    return MongoClient(mongo_uri, serverSelectionTimeoutMS=10000)["real_estate"]


def interest_collection():
    return mongo_database()["property_interest"]


# OVERVIEW: favourites, comments and ratings for every property (MongoDB, read only).
# Cached for 60 s, with its own error message, so the rest of the page still loads
# if Atlas is asleep. The property panel below reads MongoDB live, and a new favourite or
# comment clears this cache, so both parts of the page show the same totals.
def valid_rating(comment):
    # Same rule as the property panel: a number from 1 to 5.
    rating = comment.get("rating")
    return isinstance(rating, (int, float)) and not isinstance(rating, bool) and 1 <= rating <= 5


@st.cache_data(ttl=60, show_spinner=False)
def load_interest():
    docs = list(interest_collection().find(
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
            "rating_total": sum(ratings),
            # Average over rated comments only; None when there are none (never 0/5).
            "avg_rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
        })
    df = pd.DataFrame(rows, columns=["property_id", "home", "address", "favourites", "comments", "ratings",
                                     "rating_total", "avg_rating"])
    # Only homes with at least one favourite or comment.
    return df[(df["favourites"] > 0) | (df["comments"] > 0)].reset_index(drop=True)


@st.cache_data(ttl=60, show_spinner=False)
def load_most_favourited():
    # MongoDB does the ranking here, with the index favorites_desc_id_asc (app/interest_queries.py).
    return [(doc["_id"], int(doc["favorites"])) for doc in most_favourited(interest_collection())]


def clear_interest():
    # After a new favourite or comment, the totals and both rankings are read again at once.
    load_interest.clear()
    load_most_favourited.clear()


def rating_text(avg, n):
    # "4.3 of 5 from 3 ratings"; the count says how much each average is worth.
    return f"{avg:.1f} of 5 from {count_label(n, 'rating')}" if n else "no rating yet"


def show_kpis(df):
    # Key numbers from the same Mongo read as the list below.
    n_ratings = int(df["ratings"].sum())
    average = float(df["rating_total"].sum()) / n_ratings if n_ratings else None
    # Top rated: highest average; with equal averages, more ratings first.
    rated = df[df["ratings"] > 0].sort_values(["avg_rating", "ratings", "property_id"],
                                             ascending=[False, False, True])
    items = [
        {"label": "Favourites", "value": int(df["favourites"].sum()),
         "note": f"on {count_label(int((df['favourites'] > 0).sum()), 'home')}"},
        {"label": "Comments", "value": int(df["comments"].sum()),
         "note": f"on {count_label(int((df['comments'] > 0).sum()), 'home')}"},
        {"label": "Average rating", "value": f"{average:.1f} of 5" if average is not None else "No ratings",
         "note": f"from {count_label(n_ratings, 'rating')}"},
    ]
    if rated.empty:
        items.append({"label": "Top rated", "value": "—", "note": "no ratings yet"})
    else:
        top = rated.iloc[0]
        tied = int(((rated["avg_rating"] == top["avg_rating"]) & (rated["ratings"] == top["ratings"])).sum())
        place = top["home"].split(" · ", 1)[-1]  # the short address, e.g. "Villa 7, Saar"
        note = f"{place}, {rating_text(float(top['avg_rating']), int(top['ratings']))}"
        if tied > 1:
            note += f"; {tied} homes tied"
        items.append({"label": "Top rated", "value": top["property_id"], "note": note})
    stat_strip(items)


def show_talked_about(df):
    # One ranked list: favourites plus comments, most first; ties by favourites, then by ID.
    ranked = df.assign(interest=df["favourites"] + df["comments"]).sort_values(
        ["interest", "favourites", "property_id"], ascending=[False, False, True])
    shown = ranked.head(6)
    ranked_list(((r.home, f"♥ {int(r.favourites)} · {count_label(int(r.comments), 'comment')} · "
                  f"{rating_text(r.avg_rating, int(r.ratings))}", r.interest) for r in shown.itertuples()),
                "Homes buyers are talking about")
    top = ranked.iloc[0]
    text = (f"**{top['home']}** has the most buyer interest: ♥ {int(top['favourites'])} and "
            f"{count_label(int(top['comments']), 'comment')}.")
    if len(ranked) > 1:
        text += f" {count_label(len(ranked) - 1, 'other home')} have favourites or comments"
        text += f"; the top {len(shown)} are shown." if len(ranked) > len(shown) else "."
    insight(text)
    source("MongoDB Atlas, property_interest (favourites and buyer comments), read every minute. "
           "Ranked by favourites plus comments; each rating is shown with its count.")


def show_story(df):
    # What buyers wrote about the home of the story, from the same Mongo read as the list below.
    home = df[df["property_id"] == STORY_HOME]
    if home.empty or not int(home.iloc[0]["comments"]):
        story(5, "No buyer has written about this home yet. You can add the first comment below.", story_place)
        return
    row = home.iloc[0]
    rated = f", {rating_text(float(row['avg_rating']), int(row['ratings']))}" if int(row["ratings"]) else ""
    story(5, f"The numbers say how often this home was viewed. Here buyers say what they think of it: "
             f"{count_label(int(row['comments']), 'comment')}{rated}.", story_place)


try:
    with st.spinner("Reading buyer interest from MongoDB..."):
        interest = load_interest()
    interest_error = None
except Exception as error:
    interest, interest_error = None, type(error).__name__
if interest_error is None and not interest.empty:
    show_story(interest)
    show_kpis(interest)
with card("Which homes are buyers talking about?"):
    if interest_error:
        st.error(f"MongoDB could not be read ({interest_error}). Try again in a minute.")
    elif interest.empty:
        st.info("No favourites or comments yet.")
    else:
        show_talked_about(interest)


def show_most_favourited(rows, homes):
    # homes gives the short address of each property ID, from the read above.
    ranked_list(((homes.get(property_id, str(property_id)), count_label(favourites, "favourite"), favourites)
                 for property_id, favourites in rows), "Most favourited homes")
    top_id, top_count = rows[0]
    text = f"**{homes.get(top_id, top_id)}** has the most favourites: {top_count}."
    if len(rows) < 5:
        text += f" Only {count_label(len(rows), 'home')} {'has' if len(rows) == 1 else 'have'} a favourite so far."
    insight(text)
    source("MongoDB Atlas, property_interest: sorted by MongoDB from most to fewest favourites, then by "
           "property ID, top five (index favorites_desc_id_asc).")


with card("Which homes have the most favourites?"):
    try:
        favourites = load_most_favourited()
    except Exception as error:
        st.error(f"MongoDB could not be read ({type(error).__name__}). Try again in a minute.")
    else:
        if favourites:
            show_most_favourited(favourites, {} if interest is None else dict(zip(interest["property_id"], interest["home"])))
        else:
            st.info("No home has a favourite yet.")


# STEP 1: Read properties and prices from PostgreSQL (cached for 60 s, like the Operational page)
@st.cache_data(ttl=60, show_spinner=False)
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
    stop_page()

if not properties:
    st.warning("No properties found in PostgreSQL.")
    stop_page()

with card("What is known about one home?"):
    selected = st.selectbox(
        "Select a property",
        properties,
        # Opens on the home of the story (the first home if it is not in the list).
        index=next((i for i, p in enumerate(properties) if p[0] == STORY_HOME), 0),
        format_func=lambda p: f"{p[0]} - {p[1]}",
        width=520,
    )
    insight("Choose a home to see its facts from PostgreSQL and what buyers wrote in MongoDB. **Both share one property ID.**")

property_id, address, city, price = selected

# The property panel: what PostgreSQL knows about the home, then what buyers added in MongoDB.
# STEP 3: Display PostgreSQL data
with card("What does PostgreSQL hold for this home?"):
    stat_strip([
        {"label": "Property ID", "value": property_id, "note": "the key that MongoDB uses too"},
        {"label": "City", "value": city, "note": address},
        {"label": "Asking price", "value": f"BHD {price:,.0f}" if price is not None else "No price",
         "note": "from its latest listing" if price is not None else "no listing price available"},
    ])
    source("Supabase PostgreSQL: agency_listings.property and its latest listing.")

with card("What have buyers added in MongoDB?", accent=True):
    # STEP 4: Read buyer interest from MongoDB
    try:
        mongo_property = interest_collection().find_one({"_id": property_id})

    except Exception as error:
        st.error(f"MongoDB connection failed: {type(error).__name__}")
        stop_page()

    # STEP 5: Display MongoDB data
    if mongo_property is None:
        st.warning("This property is not found in MongoDB.")
        stop_page()

    comments = mongo_property.get("buyer_comments", [])
    favorites = mongo_property.get("favorites", 0)

    ratings = [
        comment["rating"]
        for comment in comments
        if isinstance(comment.get("rating"), (int, float))
        and 1 <= comment["rating"] <= 5
    ]

    average_rating = sum(ratings) / len(ratings) if ratings else 0

    stat_strip([
        {"label": "Favourites", "value": favorites},
        {"label": "Comments", "value": len(comments)},
        {"label": "Average rating", "value": f"{average_rating:.1f} of 5" if ratings else "No ratings"},
    ])

    # The comments, and beside them the button and the form that add to them.
    read_col, write_col = st.columns([1.1, 1], gap="large")

    with read_col:
        label("Buyer comments")

        if comments:
            quotes((comment.get("text", ""), comment.get("buyer", "Unknown"),
                    comment["rating"] if valid_rating(comment) else None) for comment in comments)
        else:
            st.info("No buyer comments yet.")

    with write_col:
        # STEP 6: Add to Favorites
        if st.button("Add to favourites", icon=":material/favorite:", key=f"favorite_{property_id}"):
            try:
                result = interest_collection().update_one(
                    {"_id": property_id},
                    {"$inc": {"favorites": 1}}
                )

                if result.modified_count == 1:
                    clear_interest()  # the totals and rankings above change at once too
                    st.rerun()
                else:
                    st.warning("Property was not updated.")

            except Exception as error:
                st.error(f"Failed to add favorite: {type(error).__name__}")

        # STEP 7: Add a buyer comment
        label("Add a buyer comment")

        with st.form(key=f"comment_form_{property_id}"):
            buyer_name = st.text_input("Your name")
            comment_text = st.text_area("Your comment")
            rating = st.slider("Rating", min_value=1, max_value=5, value=5)

            submitted = st.form_submit_button("Submit comment", type="primary")

        if submitted:
            if not buyer_name.strip() or not comment_text.strip():
                st.warning("Please enter your name and comment.")
            else:
                try:
                    result = interest_collection().update_one(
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
                        clear_interest()  # the totals and rankings above change at once too
                        st.rerun()
                    else:
                        st.warning("Property not found.")

                except Exception as error:
                    st.error(f"Failed to save comment: {type(error).__name__}")

    source("MongoDB Atlas, property_interest: read live for this home; the button and the form save here.")


# STEP 8: Inspection reports of the chosen home, from their own MongoDB collection
def report_rows(report):
    # One row per finding. The first report was stored with other field names than the later ones, so
    # both spellings are read; MongoDB allows this, because it has no fixed columns.
    date = report.get("inspected_at") or report.get("inspection_date")
    condition = report.get("overall_condition")
    for finding in report.get("findings") or [{}]:
        severity = finding.get("severity")
        yield {
            "Report": str(report["_id"]),
            "Date": date.strftime("%d %b %Y") if hasattr(date, "strftime") else str(date or "—"),
            "Inspector": report.get("inspector") or report.get("inspector_name") or "—",
            "Area": finding.get("area") or "—",
            "Condition": finding.get("condition") or condition or "—",
            "Severity": severity or "—",
            "Finding": finding.get("note") or finding.get("description") or "—",
        }


with card("What do the inspection reports say?"):
    try:
        reports = list(inspection_reports(mongo_database()["inspection_reports"], property_id))
    except Exception as error:
        st.error(f"MongoDB could not be read ({type(error).__name__}). Try again in a minute.")
    else:
        if reports:
            insight(f"Home {property_id} has **{count_label(len(reports), 'inspection report')}**. All reports here are sample data.")
            st.dataframe(pd.DataFrame([row for report in reports for row in report_rows(report)]),
                         hide_index=True, width="stretch", alt=f"Inspection reports of home {property_id}")
        else:
            st.info(f"Home {property_id} has no inspection report yet.")
        source("MongoDB Atlas, inspection_reports: read live by property_id (index property_id_1).")

next_page("pages/5_Semantic_Search.py", "Semantic Search", "Can a new buyer find it without knowing its number?")
