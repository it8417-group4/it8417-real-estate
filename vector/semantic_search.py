# Flow 6 (S5): semantic search over property descriptions, enriched with relational data.
# Reusable module: no Streamlit, so the CLI (02_search.py) and the dashboard page can both import
# it. The caller supplies an open psycopg2 connection and the model from load_model().

# The only place the embedding settings live: 01_embed_properties.py imports them too, so stored
# descriptions and queries are always embedded with the same model and the same settings.
MODEL = "all-MiniLM-L6-v2"
DIMS = 384


def load_model():
    # Runs in this process on the CPU: no API key, and no text is sent to an external service.
    # The weights (about 90 MB) are downloaded from Hugging Face once, then read from disk.
    # Imported here, not at the top, so a script that has nothing to embed does not load PyTorch.
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(f"sentence-transformers/{MODEL}", device="cpu")


def embed(model, texts):
    # One 384-number vector per text, scaled to length 1 (L2-normalised).
    # MiniLM has no separate document and query modes: both are embedded exactly the same way.
    return model.encode(texts, normalize_embeddings=True, show_progress_bar=False)


# One statement:
#  1. "nearest" takes the k closest embeddings. <=> is pgvector's cosine distance
#     (0 = same direction, 1 = unrelated, 2 = opposite). Ranking inside this subquery keeps
#     ORDER BY ... LIMIT directly on the vector table, which is the shape the HNSW index serves.
#  2. Join the property for its details.
#  3. LEFT JOIN LATERAL picks ONE listing per property (the most recent), so a property with
#     several listings does not appear twice; LEFT keeps a property that has no listing at all.
#     The agent comes from that same listing.
SEARCH_SQL = """
WITH nearest AS (
    SELECT property_id, embedding <=> %(query_vec)s::vector AS distance
      FROM vector_store.property_embeddings
     ORDER BY embedding <=> %(query_vec)s::vector
     LIMIT %(k)s
)
SELECT n.property_id,
       n.distance,
       p.address,
       p.city,
       p.property_type,
       p.bedrooms,
       l.asking_price,
       l.agent_name
  FROM nearest n
  JOIN agency_listings.property p ON p.property_id = n.property_id
  LEFT JOIN LATERAL (
        SELECT li.asking_price, a.full_name AS agent_name
          FROM agency_listings.listing li
          JOIN agency_listings.agent a ON a.agent_id = li.agent_id
         WHERE li.property_id = n.property_id
         ORDER BY li.listed_at DESC NULLS LAST, li.listing_id DESC
         LIMIT 1
       ) l ON TRUE
 ORDER BY n.distance
"""


def to_pgvector(vec):
    # pgvector accepts the text form '[x1,x2,...]', cast with ::vector in the SQL.
    return "[" + ",".join(f"{x:.8f}" for x in vec) + "]"


def use_vector_schema(cur):
    # Supabase installs pgvector in the "extensions" schema; put that schema on the search
    # path so "vector" and the <=> operator resolve (same approach as 01_embed_properties.py).
    cur.execute("SELECT extnamespace::regnamespace::text FROM pg_extension WHERE extname = 'vector'")
    cur.execute(f"SET search_path = public, {cur.fetchone()[0]}")


def search(conn, model, query_text, k=5):
    # Returns up to k dicts, most similar first.
    # similarity = 1 - cosine distance, so 1.0 means the same meaning and higher is better,
    # which is easier to read than a distance where lower is better.
    query_vec = to_pgvector(embed(model, [query_text])[0])
    with conn.cursor() as cur:
        use_vector_schema(cur)
        cur.execute(SEARCH_SQL, {"query_vec": query_vec, "k": k})
        rows = cur.fetchall()
    return [
        {
            "property_id": pid,
            "similarity": round(1 - distance, 4),
            "address": address,
            "city": city,
            "property_type": property_type,
            "bedrooms": bedrooms,                                     # may be None
            "price": float(price) if price is not None else None,    # None if no listing
            "agent": agent,                                           # None if no listing
        }
        for pid, distance, address, city, property_type, bedrooms, price, agent in rows
    ]
