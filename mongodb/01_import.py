"""
01_import.py · Owner: S4 · Week 1, Task 4 (Flow 2: PostgreSQL → MongoDB)

Reads every agency property with its asking price from Supabase and upserts it into
real_estate.property_interest with _id = PostgreSQL property_id (original IDs preserved).

Idempotent: re-running updates the same documents instead of creating duplicates, and only
the imported fields are overwritten, so Step 2 fields added later in MongoDB
(buyer_comments[], favorites) survive a re-import.

Setup: MONGODB_URI and DATABASE_URL in the git-ignored .env (values from the vault).
    pip install pymongo psycopg2-binary python-dotenv
"""
import os
from datetime import datetime, timezone
import psycopg2
from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne

load_dotenv()  # finds the .env in the repo root

# One row per property. A property can have several listings (1:N), so DISTINCT ON keeps one:
# an Active listing first, then the most recent. LEFT JOIN keeps properties with no listing
# (their price is NULL) so the document count still equals the property count.
PROPERTY_SQL = """
    SELECT DISTINCT ON (p.property_id)
           p.property_id, p.address, l.asking_price
      FROM agency_listings.property p
      LEFT JOIN agency_listings.listing l ON l.property_id = p.property_id
     ORDER BY p.property_id,
              (l.status = 'Active') DESC NULLS LAST,
              l.listed_at DESC NULLS LAST,
              l.listing_id DESC
"""


def read_properties(url):
    conn = psycopg2.connect(url, sslmode="require", connect_timeout=15)
    try:
        with conn.cursor() as cur:
            cur.execute(PROPERTY_SQL)
            return cur.fetchall()
    finally:
        conn.close()


def to_upsert(property_id, address, price):
    # NUMERIC arrives as Decimal, which MongoDB can't store directly; a float is fine for
    # display. Exact money values stay in PostgreSQL.
    return UpdateOne(
        {"_id": int(property_id)},
        {"$set": {"address": address, "price": float(price) if price is not None else None,
                  "imported_at": datetime.now(timezone.utc)}},
        upsert=True,
    )


def main():
    rows = read_properties(os.environ["DATABASE_URL"])
    if not rows:
        print("No properties found in agency_listings.property; nothing imported.")
        return

    client = MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=10000)
    try:
        collection = client["real_estate"]["property_interest"]
        result = collection.bulk_write([to_upsert(*row) for row in rows])

        # Definition of done: document count = PostgreSQL row count.
        ids = [int(row[0]) for row in rows]
        imported = collection.count_documents({"_id": {"$in": ids}})
        print(f"PostgreSQL properties: {len(rows)}")
        print(f"Inserted: {result.upserted_count} | updated: {result.modified_count} | "
              f"unchanged: {result.matched_count - result.modified_count}")
        print(f"MongoDB documents for these ids: {imported} | match: {imported == len(rows)}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
