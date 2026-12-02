# Flow 6 (S5): command-line semantic search.
# Usage: .venv\Scripts\python.exe vector/02_search.py "2-bedroom flat with parking"
# Thin wrapper: reads the database secret, loads the local model, calls semantic_search.search
# and prints a table.
import os
import sys
import tomllib
from pathlib import Path

import psycopg2

from semantic_search import DIMS, MODEL, load_model, search

DEFAULT_QUERY = "3-bedroom near the beach with a garden"
SECRETS_FILE = Path(__file__).resolve().parent.parent / ".streamlit" / "secrets.toml"


def get_secret(name):
    # Same secrets file the Streamlit app uses; environment variable as fallback. Never printed.
    if SECRETS_FILE.exists():
        with open(SECRETS_FILE, "rb") as f:
            value = tomllib.load(f).get(name)
        if value:
            return value
    value = os.getenv(name)
    if not value:
        sys.exit(f"{name} not found in .streamlit/secrets.toml or the environment.")
    return value


def show(value):
    # NULL bedrooms / price / agent print as "-".
    return "-" if value is None else str(value)


def print_table(results):
    # Address and city columns are as wide as their longest value, so rows stay aligned.
    addr_w = max([len("address")] + [len(r["address"]) for r in results])
    city_w = max([len("city")] + [len(r["city"]) for r in results])
    header = (f"{'rank':>4}  {'similarity':>10}  {'property_id':>11}  {'address':<{addr_w}}  "
              f"{'city':<{city_w}}  {'bedrooms':>8}  {'price':>10}  agent")
    print(header)
    print("-" * len(header))
    for rank, r in enumerate(results, start=1):
        price = "-" if r["price"] is None else f"{r['price']:,.0f}"
        print(f"{rank:>4}  {r['similarity']:>10.4f}  {r['property_id']:>11}  {r['address']:<{addr_w}}  "
              f"{r['city']:<{city_w}}  {show(r['bedrooms']):>8}  {price:>10}  {show(r['agent'])}")


def main():
    query = " ".join(sys.argv[1:]) or DEFAULT_QUERY
    model = load_model()
    conn = psycopg2.connect(get_secret("SUPABASE_POOLER_URL"), sslmode="require", connect_timeout=15)
    try:
        results = search(conn, model, query, k=5)
    finally:
        conn.close()
    print(f"Model: {MODEL} ({DIMS} dimensions, local)")
    print(f"Query: {query}\n")
    print_table(results)


if __name__ == "__main__":
    main()
