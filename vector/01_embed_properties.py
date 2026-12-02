# Flow 5 (S5): embed every property description into pgvector with the local MiniLM model.
# Reads agency_listings.property, embeds new or changed descriptions, and upserts them into
# vector_store.property_embeddings. Safe to re-run: unchanged descriptions are skipped.
# Only objects in the vector_store schema are created or changed; agency_listings is read-only here.
#
# Usage: python vector/01_embed_properties.py
#        python vector/01_embed_properties.py --rebuild   (after a change of model or dimension:
#            deletes every stored vector, changes the column, re-embeds all and rebuilds the index)
import hashlib
import os
import sys
import tomllib
from pathlib import Path

import numpy as np
import psycopg2
from psycopg2.extras import execute_values

from semantic_search import DIMS, MODEL, embed, load_model, to_pgvector

TABLE = "vector_store.property_embeddings"
INDEX = "property_embeddings_embedding_hnsw_idx"
NORM_TOLERANCE = 0.001

REPO_ROOT = Path(__file__).resolve().parent.parent
SECRETS_FILE = REPO_ROOT / ".streamlit" / "secrets.toml"


def get_secret(name):
    # Same secrets file the Streamlit app uses; environment variable as fallback.
    # Values are never printed.
    if SECRETS_FILE.exists():
        with open(SECRETS_FILE, "rb") as f:
            value = tomllib.load(f).get(name)
        if value:
            return value
    value = os.getenv(name)
    if not value:
        sys.exit(f"{name} not found in .streamlit/secrets.toml or the environment.")
    return value


def setup_table(cur):
    # Enable pgvector (no-op if already on). Supabase installs extensions in the "extensions"
    # schema, so we look up where the vector type lives and add that schema to the search path;
    # then "vector" and "vector_cosine_ops" resolve whichever schema it is in.
    cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
    cur.execute("SELECT extnamespace::regnamespace::text FROM pg_extension WHERE extname = 'vector'")
    ext_schema = cur.fetchone()[0]
    cur.execute(f"SET search_path = public, {ext_schema}")

    # Our own schema, so nothing in agency_listings or franchise_office is touched.
    cur.execute("CREATE SCHEMA IF NOT EXISTS vector_store")
    cur.execute(
        f"""CREATE TABLE IF NOT EXISTS {TABLE} (
                property_id      BIGINT PRIMARY KEY REFERENCES agency_listings.property(property_id),
                description      TEXT NOT NULL,
                description_hash TEXT NOT NULL,
                embedding        vector({DIMS}) NOT NULL,
                model            TEXT NOT NULL,
                embedded_at      TIMESTAMPTZ NOT NULL DEFAULT now()
            )"""
    )


def stored_dims(cur):
    # Dimension of the existing column: CREATE TABLE IF NOT EXISTS never changes it.
    # For pgvector columns, atttypmod is the dimension, e.g. 384 for vector(384).
    cur.execute(
        "SELECT atttypmod FROM pg_attribute WHERE attrelid = %s::regclass AND attname = 'embedding'",
        (TABLE,),
    )
    return cur.fetchone()[0]


def reset_vectors(cur):
    # Vectors from another model cannot be converted, so clear them and change the column.
    # Altering the table (rather than dropping it) keeps its keys and grants. The caller commits
    # only after the new vectors and the index are in, so a failure leaves the old table as it was.
    cur.execute(f"DROP INDEX IF EXISTS {TABLE.split('.')[0]}.{INDEX}")
    cur.execute(f"TRUNCATE {TABLE}")
    cur.execute(f"ALTER TABLE {TABLE} ALTER COLUMN embedding TYPE vector({DIMS})")


def read_properties(cur):
    # Source rows: only properties that actually have a description.
    cur.execute(
        "SELECT property_id, description FROM agency_listings.property WHERE description IS NOT NULL"
    )
    return cur.fetchall()


def sha256(text):
    # Fingerprint of the description; if the text changes, the hash changes.
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def find_changed(cur, properties):
    # Compare each description's hash and the model with what was stored last time. New
    # properties, edited descriptions and vectors from another model all need embedding.
    cur.execute(f"SELECT property_id, description_hash, model FROM {TABLE}")
    stored = {pid: (digest, model) for pid, digest, model in cur.fetchall()}
    return [(pid, text) for pid, text in properties if stored.get(pid) != (sha256(text), MODEL)]


def check_vectors(vectors, count):
    # Stop before anything is written if a vector has the wrong size or is not unit length.
    # With unit vectors, cosine similarity equals the dot product.
    if vectors.shape != (count, DIMS):
        sys.exit(f"Unexpected vector shape {vectors.shape}, nothing was written.")
    if np.any(np.abs(np.linalg.norm(vectors, axis=1) - 1.0) > NORM_TOLERANCE):
        sys.exit("A vector is not unit length, nothing was written.")


def upsert(cur, rows, vectors):
    # Insert new rows; if the property already has an embedding, overwrite it.
    # execute_values sends the whole batch in one statement.
    execute_values(
        cur,
        f"""INSERT INTO {TABLE}
               (property_id, description, description_hash, embedding, model)
           VALUES %s
           ON CONFLICT (property_id) DO UPDATE SET
               description      = EXCLUDED.description,
               description_hash = EXCLUDED.description_hash,
               embedding        = EXCLUDED.embedding,
               model            = EXCLUDED.model,
               embedded_at      = now()""",
        [(pid, text, sha256(text), to_pgvector(vec), MODEL) for (pid, text), vec in zip(rows, vectors)],
        template="(%s, %s, %s, %s::vector, %s)",
    )


def create_index(cur):
    # HNSW index with cosine distance, matching the <=> operator used for search.
    cur.execute(
        f"""CREATE INDEX IF NOT EXISTS {INDEX}
               ON {TABLE}
               USING hnsw (embedding vector_cosine_ops)"""
    )


def main():
    args = sys.argv[1:]
    if args not in ([], ["--rebuild"]):
        sys.exit("Usage: python vector/01_embed_properties.py [--rebuild]")
    rebuild = bool(args)

    conn = psycopg2.connect(get_secret("SUPABASE_POOLER_URL"), sslmode="require", connect_timeout=15)
    try:
        with conn.cursor() as cur:
            setup_table(cur)
            conn.commit()

            dims = stored_dims(cur)
            if dims != DIMS and not rebuild:
                sys.exit(f"The column is vector({dims}) but {MODEL} needs vector({DIMS}). "
                         "Nothing was changed. Re-run with --rebuild to replace every stored vector.")

            properties = read_properties(cur)
            changed = properties if rebuild else find_changed(cur, properties)
            conn.rollback()   # end the read transaction before the model loads

            # Embed first, write afterwards: the table is touched only once every vector is ready.
            if changed:
                vectors = embed(load_model(), [text for _, text in changed])
                check_vectors(vectors, len(changed))
                if rebuild:
                    reset_vectors(cur)
                upsert(cur, changed, vectors)
            create_index(cur)
            conn.commit()

            cur.execute(f"SELECT count(*) FROM {TABLE}")
            total = cur.fetchone()[0]
    finally:
        conn.close()   # anything not committed is rolled back

    print(f"Model:             {MODEL} ({DIMS} dimensions, local)")
    print(f"Properties read:   {len(properties)}")
    print(f"Embedded:          {len(changed)}")
    print(f"Skipped unchanged: {len(properties) - len(changed)}")
    print(f"Rows in table:     {total}")


if __name__ == "__main__":
    main()
