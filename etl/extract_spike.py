"""
extract_spike.py · Owner: Ahmed (S2) · Week 1, Task 2

Pull was chosen (see docs/data_path.md), so Databricks reads Supabase itself.
This script is the local side of the check: it counts rows in the Supabase
source tables, so we can compare them with the bronze counts.

Reusable: Sync now (Week 3) and the Data Quality page call source_row_counts()
to show the "before" numbers.

Setup: put SUPABASE_POOLER_URL in your git-ignored .env file
(value from the group vault). Never commit it.
    pip install psycopg2-binary python-dotenv
"""
import os

import psycopg2
from dotenv import load_dotenv

load_dotenv()  # reads .env in the current folder

# The 8 operational tables (S1), same list as databricks/02_extract_bronze.py
SOURCE_TABLES = [
    "agency_listings.agent", "agency_listings.property",
    "agency_listings.listing", "agency_listings.viewing",
    "franchise_office.realtor", "franchise_office.unit",
    "franchise_office.prospect", "franchise_office.showing",
]


def source_row_counts(tables=SOURCE_TABLES):
    """Return {table: row_count} for each Supabase source table."""
    url = os.environ["SUPABASE_POOLER_URL"]  # KeyError = .env not set up
    counts = {}
    with psycopg2.connect(url, sslmode="require") as conn:
        with conn.cursor() as cur:
            for table in tables:
                # Table names come from our own list above, not from user input.
                cur.execute(f"SELECT COUNT(*) FROM {table}")
                counts[table] = cur.fetchone()[0]
    return counts


if __name__ == "__main__":
    for table, n in source_row_counts().items():
        print(f"{table}: {n} rows")
