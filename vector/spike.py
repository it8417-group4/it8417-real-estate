# Embedding test in pgvector (Week 1, S5 Task 2).
# Same comparison as spike_local.py, but the vectors are stored in scratch pgvector tables in
# Supabase and the top 3 matches come from PostgreSQL itself, ranked by cosine distance (<=>).
# Scratch objects live in their own schema (vector_scratch) so nothing of S1's is touched,
# and the tables are dropped and recreated on every run so the script can be re-run.
import time

import psycopg2
from google import genai
from sentence_transformers import SentenceTransformer

from spike_local import (
    GEMINI_DIMS, GEMINI_MODEL, LOCAL_MODEL, QUERY, TOP_K,
    embed_gemini, l2_normalise, load_descriptions, require_env,
)

SCHEMA = "vector_scratch"


def to_pgvector(vec):
    # pgvector accepts the text form '[x1,x2,...]', so no extra Python package is needed.
    return "[" + ",".join(f"{x:.8f}" for x in vec) + "]"


def prepare_extension(cur):
    # The vector extension is normally enabled already (S1, Supabase dashboard); IF NOT EXISTS
    # makes this a no-op then. Supabase installs extensions in the "extensions" schema, so we
    # look up where the vector type lives and put that schema on the search path.
    cur.execute("CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions")
    cur.execute("SELECT extnamespace::regnamespace::text FROM pg_extension WHERE extname = 'vector'")
    ext_schema = cur.fetchone()[0]
    cur.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
    cur.execute(f"SET search_path = {SCHEMA}, {ext_schema}, public")


def load_table(cur, table, dims, property_ids, texts, vectors):
    # One table per model because a vector column has a fixed dimension (1536 vs 384).
    cur.execute(f"DROP TABLE IF EXISTS {SCHEMA}.{table}")
    cur.execute(
        f"""CREATE TABLE {SCHEMA}.{table} (
                property_id BIGINT PRIMARY KEY,
                description TEXT NOT NULL,
                embedding   vector({dims}) NOT NULL
            )"""
    )
    cur.executemany(
        f"INSERT INTO {SCHEMA}.{table} (property_id, description, embedding) VALUES (%s, %s, %s::vector)",
        [(pid, text, to_pgvector(vec)) for pid, text, vec in zip(property_ids, texts, vectors)],
    )
    # No index: with 10 rows a full scan is instant. The real table will get an HNSW index.


def search(cur, table, query_vec):
    # <=> is pgvector's cosine distance (0 = same direction). Similarity = 1 - distance.
    q = to_pgvector(query_vec)
    cur.execute(
        f"""SELECT property_id, embedding <=> %s::vector AS distance
              FROM {SCHEMA}.{table}
             ORDER BY embedding <=> %s::vector
             LIMIT %s""",
        (q, q, TOP_K),
    )
    return cur.fetchall()


def report(name, dims, embed_seconds, query_ms, rows):
    print(f"\n=== {name} ===")
    print(f"Vector dimension: {dims}")
    print(f"Embedding time: {embed_seconds:.2f} s | pgvector query time: {query_ms:.1f} ms")
    print(f"Top {TOP_K} for query: '{QUERY}'")
    for rank, (pid, distance) in enumerate(rows, start=1):
        print(f"  {rank}. property_id={pid}  cosine distance={distance:.4f}  similarity={1 - distance:.4f}")


def main():
    # Step 1: inputs and secrets (from the repo-root .env, never printed).
    property_ids, texts = load_descriptions()
    gemini_key = require_env("GEMINI_API_KEY")
    db_url = require_env("SUPABASE_POOLER_URL")

    # Step 2: embed with both models, L2-normalised (required for reduced-dimension Gemini).
    client = genai.Client(api_key=gemini_key)
    start = time.perf_counter()
    gemini_docs = embed_gemini(client, texts, "RETRIEVAL_DOCUMENT")
    gemini_query = embed_gemini(client, [QUERY], "RETRIEVAL_QUERY")[0]
    gemini_seconds = time.perf_counter() - start

    local_model = SentenceTransformer(LOCAL_MODEL)  # load time excluded, as in spike_local.py
    start = time.perf_counter()
    local_docs = l2_normalise(local_model.encode(texts))
    local_query = l2_normalise(local_model.encode([QUERY]))[0]
    local_seconds = time.perf_counter() - start

    # Step 3: store both sets in scratch pgvector tables and let PostgreSQL rank them.
    # One transaction: if anything fails, nothing is left half-written.
    conn = psycopg2.connect(db_url, sslmode="require", connect_timeout=15)
    try:
        with conn, conn.cursor() as cur:
            prepare_extension(cur)
            runs = [
                (f"Gemini ({GEMINI_MODEL})", "spike_gemini", GEMINI_DIMS, gemini_docs, gemini_query, gemini_seconds),
                (f"Local ({LOCAL_MODEL})", "spike_minilm", local_docs.shape[1], local_docs, local_query, local_seconds),
            ]
            for name, table, dims, docs, query, embed_seconds in runs:
                load_table(cur, table, dims, property_ids, texts, docs)
                start = time.perf_counter()
                rows = search(cur, table, query)
                query_ms = (time.perf_counter() - start) * 1000
                report(name, dims, embed_seconds, query_ms, rows)
    finally:
        conn.close()
    print(f"\nScratch tables: {SCHEMA}.spike_gemini, {SCHEMA}.spike_minilm")


if __name__ == "__main__":
    main()
