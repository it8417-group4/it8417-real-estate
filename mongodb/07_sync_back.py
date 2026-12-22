# Flow 4 (S4): aggregates comments, ratings and favourites per property in MongoDB and upserts the totals
# into agency_listings.property_interest_summary in one transaction (docs/sync_back_target.md).
import tomllib
from pathlib import Path
import psycopg2

# Load database connection securely
with Path(".streamlit/secrets.toml").open("rb") as file:
    secrets = tomllib.load(file)

postgres_url = secrets["SUPABASE_POOLER_URL"]

# Connect to Supabase PostgreSQL
conn = psycopg2.connect(
    postgres_url,
    sslmode="require",
    connect_timeout=10
)

try:
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT
                current_user,
                has_schema_privilege(
                    current_user, 'agency_listings', 'USAGE'
                ),
                has_table_privilege(
                    current_user,
                    'agency_listings.property_interest_summary',
                    'SELECT'
                ),
                has_table_privilege(
                    current_user,
                    'agency_listings.property_interest_summary',
                    'INSERT'
                ),
                has_table_privilege(
                    current_user,
                    'agency_listings.property_interest_summary',
                    'UPDATE'
                )
        """)

        role, schema_usage, can_read, can_insert, can_update = cursor.fetchone()

        print("PostgreSQL connected successfully!")
        print("Database role:", role)
        print("Schema access:", schema_usage)
        print("SELECT permission:", can_read)
        print("INSERT permission:", can_insert)
        print("UPDATE permission:", can_update)

        cursor.execute("""
            SELECT relrowsecurity
            FROM pg_class
            WHERE oid = 'agency_listings.property_interest_summary'::regclass
        """)

        print("RLS enabled:", cursor.fetchone()[0])

finally:
    conn.close()

# STEP 2: Prepare MongoDB totals (read-only preview)
from pymongo import MongoClient

with MongoClient(
    secrets["MONGODB_URI"],
    serverSelectionTimeoutMS=10000
) as mongo_client:
    collection = mongo_client["real_estate"]["property_interest"]

    documents = list(collection.find(
        {},
        {"buyer_comments": 1, "favorites": 1}
    ))

# Verify MongoDB IDs against PostgreSQL property IDs
with psycopg2.connect(
    postgres_url,
    sslmode="require",
    connect_timeout=10
) as pg_conn:
    with pg_conn.cursor() as cursor:
        cursor.execute(
            "SELECT property_id FROM agency_listings.property"
        )
        postgres_ids = {row[0] for row in cursor.fetchall()}

print("\nFLOW 4 - SYNC-BACK PREVIEW")
print("MongoDB properties:", len(documents))
print("PostgreSQL properties:", len(postgres_ids))

invalid_ids = []

for doc in sorted(documents, key=lambda d: d["_id"]):
    property_id = doc["_id"]

    if property_id not in postgres_ids:
        invalid_ids.append(property_id)
        continue

    comments = doc.get("buyer_comments", [])
    ratings = [
        c["rating"]
        for c in comments
        if isinstance(c.get("rating"), (int, float))
        and not isinstance(c.get("rating"), bool)
        and 1 <= c["rating"] <= 5
    ]

    avg_rating = (
        round(sum(ratings) / len(ratings), 2)
        if ratings else None
    )

    print(
        f"Property {property_id}: "
        f"comments={len(comments)}, "
        f"avg_rating={avg_rating}, "
        f"favorites={doc.get('favorites', 0)}"
    )

print("\nInvalid property references:", invalid_ids)
print("No PostgreSQL records were modified.")

# STEP 3: Verify PostgreSQL RLS configuration
# Read-only: no database records are modified

with psycopg2.connect(
    postgres_url,
    sslmode="require",
    connect_timeout=10
) as pg_conn:
    with pg_conn.cursor() as cursor:

        cursor.execute("""
            SELECT
                c.relrowsecurity,
                c.relforcerowsecurity,
                pg_get_userbyid(c.relowner),
                r.rolsuper,
                r.rolbypassrls
            FROM pg_class c
            JOIN pg_roles r ON r.rolname = current_user
            WHERE c.oid =
                'agency_listings.property_interest_summary'::regclass
        """)

        rls_enabled, force_rls, table_owner, is_superuser, bypass_rls = cursor.fetchone()

        print("\nFLOW 4 - RLS VERIFICATION")
        print("RLS enabled:", rls_enabled)
        print("Force RLS:", force_rls)
        print("Table owner:", table_owner)
        print("Current role is superuser:", is_superuser)
        print("Current role bypasses RLS:", bypass_rls)

        cursor.execute("""
            SELECT policyname, cmd, roles, qual, with_check
            FROM pg_policies
            WHERE schemaname = 'agency_listings'
              AND tablename = 'property_interest_summary'
        """)

        policies = cursor.fetchall()

        print("RLS policies:", len(policies))

        for policy in policies:
            print("Policy:", policy)

print("RLS verification finished. No data modified.")

# STEP 4: Prepare and validate summary rows
# No database writes happen in this section.

# Confirm MongoDB and PostgreSQL property IDs match
mongo_ids = {doc["_id"] for doc in documents}

if mongo_ids != postgres_ids:
    raise ValueError("Property IDs do not match. Sync cancelled.")

# Prepare summary rows from MongoDB
summary_rows = []

for doc in documents:
    comments = doc.get("buyer_comments", [])

    ratings = [
        c["rating"]
        for c in comments
        if isinstance(c.get("rating"), (int, float))
        and not isinstance(c.get("rating"), bool)
        and 1 <= c["rating"] <= 5
    ]

    avg_rating = (
        round(sum(ratings) / len(ratings), 2)
        if ratings else None
    )

    summary_rows.append((
        doc["_id"],
        len(comments),
        avg_rating,
        doc.get("favorites", 0)
    ))

#
# STEP 5: Perform actual Flow 4 sync-back

if len(summary_rows) != len(postgres_ids):
    raise ValueError("Property count mismatch. Sync cancelled.")

sync_conn = psycopg2.connect(
    postgres_url,
    sslmode="require",
    connect_timeout=10
)

try:
    with sync_conn.cursor() as cursor:
        for row in summary_rows:
            cursor.execute("""
                INSERT INTO agency_listings.property_interest_summary
                    (property_id, comment_count, avg_rating,
                     favorites_count, synced_at)
                VALUES (%s, %s, %s, %s, NOW())
                ON CONFLICT (property_id)
                DO UPDATE SET
                    comment_count = EXCLUDED.comment_count,
                    avg_rating = EXCLUDED.avg_rating,
                    favorites_count = EXCLUDED.favorites_count,
                    synced_at = EXCLUDED.synced_at
            """, row)

        cursor.execute("""
            SELECT COUNT(*)
            FROM agency_listings.property_interest_summary
            WHERE property_id = ANY(%s)
        """, ([row[0] for row in summary_rows],))

        synced_count = cursor.fetchone()[0]

        if synced_count != len(summary_rows):
            raise ValueError("Sync verification failed.")

        cursor.execute("""
            SELECT property_id, comment_count,
                   avg_rating, favorites_count
            FROM agency_listings.property_interest_summary
            WHERE property_id = 1001
        """)
        property_1001 = cursor.fetchone()

    sync_conn.commit()

    print("\nFLOW 4 - LIVE SYNC")
    print("Summaries synchronized:", synced_count)
    print("Property 1001:", property_1001)
    print("LIVE SYNC COMMITTED SUCCESSFULLY!")

except Exception:
    sync_conn.rollback()
    print("Sync failed. Changes rolled back.")
    raise

finally:
    sync_conn.close()
