# Flow 5 (S5): embed every property description into pgvector.
# Reads agency_listings.property, embeds new or changed descriptions with Gemini, and upserts
# them into vector_store.property_embeddings. Safe to re-run: unchanged descriptions are skipped.
# Only objects in the vector_store schema are created; agency_listings is read-only here.
import hashlib
import os
import sys
import time
import tomllib
from pathlib import Path

import numpy as np
import psycopg2
from psycopg2.extras import execute_values
from google import genai
from google.genai import errors, types

MODEL = "gemini-embedding-001"
DIMS = 1536
TASK_TYPE = "RETRIEVAL_DOCUMENT"
BATCH_SIZE = 50          # max texts per Gemini call
MAX_ATTEMPTS = 5         # retries on rate limit (HTTP 429)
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
        f"""CREATE TABLE IF NOT EXISTS vector_store.property_embeddings (
                property_id      BIGINT PRIMARY KEY REFERENCES agency_listings.property(property_id),
                description      TEXT NOT NULL,
                description_hash TEXT NOT NULL,
                embedding        vector({DIMS}) NOT NULL,
                model            TEXT NOT NULL,
                embedded_at      TIMESTAMPTZ NOT NULL DEFAULT now()
            )"""
    )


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
    # Compare each description's hash with the one stored last time.
    # New properties (no stored hash) and edited descriptions (different hash) need embedding.
    cur.execute("SELECT property_id, description_hash FROM vector_store.property_embeddings")
    stored = dict(cur.fetchall())
    return [(pid, text) for pid, text in properties if stored.get(pid) != sha256(text)]


def embed_batch(client, texts):
    # One Gemini call for up to BATCH_SIZE texts. On a rate limit (429) wait and retry,
    # doubling the wait each time (10, 20, 40, 80 s). Any other error (e.g. bad model or
    # dimension) is raised straight away so the run stops with the real message.
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = client.models.embed_content(
                model=MODEL,
                contents=texts,
                config=types.EmbedContentConfig(task_type=TASK_TYPE, output_dimensionality=DIMS),
            )
            vectors = np.array([e.values for e in response.embeddings], dtype=np.float32)
            assert vectors.shape == (len(texts), DIMS), f"unexpected shape {vectors.shape}"
            return vectors
        except errors.APIError as e:
            if e.code != 429 or attempt == MAX_ATTEMPTS:
                raise
            wait = 10 * 2 ** (attempt - 1)
            print(f"  rate limited (429), attempt {attempt}/{MAX_ATTEMPTS}, waiting {wait} s")
            time.sleep(wait)


def normalise(vectors):
    # Scale every vector to length 1. Gemini vectors below 3072 dims are not unit length,
    # and with unit vectors cosine similarity equals the dot product.
    vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    norms = np.linalg.norm(vectors, axis=1)
    assert np.all(np.abs(norms - 1.0) <= NORM_TOLERANCE), "a vector is not unit length"
    return vectors


def to_pgvector(vec):
    # pgvector accepts the text form '[x1,x2,...]', so no pgvector Python package is needed.
    return "[" + ",".join(f"{x:.8f}" for x in vec) + "]"


def upsert(cur, rows, vectors):
    # Insert new rows; if the property already has an embedding, overwrite it.
    # execute_values sends the whole batch in one statement.
    execute_values(
        cur,
        """INSERT INTO vector_store.property_embeddings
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
        """CREATE INDEX IF NOT EXISTS property_embeddings_embedding_hnsw_idx
               ON vector_store.property_embeddings
               USING hnsw (embedding vector_cosine_ops)"""
    )


def main():
    client = genai.Client(api_key=get_secret("GEMINI_API_KEY"))
    conn = psycopg2.connect(get_secret("SUPABASE_POOLER_URL"), sslmode="require", connect_timeout=15)
    try:
        with conn.cursor() as cur:
            setup_table(cur)
            conn.commit()

            properties = read_properties(cur)
            changed = find_changed(cur, properties)

            # Embed and save one batch at a time, committing each batch, so a failure
            # halfway keeps the finished batches and a re-run only does the rest.
            for start in range(0, len(changed), BATCH_SIZE):
                batch = changed[start:start + BATCH_SIZE]
                vectors = normalise(embed_batch(client, [text for _, text in batch]))
                upsert(cur, batch, vectors)
                conn.commit()

            create_index(cur)
            conn.commit()

            cur.execute("SELECT count(*) FROM vector_store.property_embeddings")
            total = cur.fetchone()[0]
    finally:
        conn.close()

    print(f"Properties read:   {len(properties)}")
    print(f"Embedded:          {len(changed)}")
    print(f"Skipped unchanged: {len(properties) - len(changed)}")
    print(f"Rows in table:     {total}")


if __name__ == "__main__":
    main()
