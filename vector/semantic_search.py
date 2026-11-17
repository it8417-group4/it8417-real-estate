# Flow 6 (S5): semantic search over property descriptions, enriched with relational data.
# Reusable module: no Streamlit and no file I/O, so the CLI (02_search.py) and the dashboard
# page can both import it. The caller supplies an open psycopg2 connection and a Gemini client.
import numpy as np
from google.genai import types

# Locked settings: must match vector/01_embed_properties.py, or query and stored vectors
# would live in different vector spaces and the distances would be meaningless.
MODEL = "gemini-embedding-001"
DIMS = 1536
TASK_TYPE = "RETRIEVAL_QUERY"   # stored descriptions used RETRIEVAL_DOCUMENT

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


def embed_query(client, text):
    # Embed the search text and scale it to length 1. Stored vectors were normalised the same
    # way; with both at length 1, cosine distance depends only on direction, so scores are
    # comparable across queries (Gemini vectors below 3072 dims are not unit length by default).
    response = client.models.embed_content(
        model=MODEL,
        contents=[text],
        config=types.EmbedContentConfig(task_type=TASK_TYPE, output_dimensionality=DIMS),
    )
    vec = np.array(response.embeddings[0].values, dtype=np.float32)
    return vec / np.linalg.norm(vec)


def to_pgvector(vec):
    # pgvector accepts the text form '[x1,x2,...]', cast with ::vector in the SQL.
    return "[" + ",".join(f"{x:.8f}" for x in vec) + "]"


def use_vector_schema(cur):
    # Supabase installs pgvector in the "extensions" schema; put that schema on the search
    # path so "vector" and the <=> operator resolve (same approach as 01_embed_properties.py).
    cur.execute("SELECT extnamespace::regnamespace::text FROM pg_extension WHERE extname = 'vector'")
    cur.execute(f"SET search_path = public, {cur.fetchone()[0]}")


def search(conn, client, query_text, k=5):
    # Returns up to k dicts, most similar first.
    # similarity = 1 - cosine distance, so 1.0 means the same meaning and higher is better,
    # which is easier to read than a distance where lower is better.
    query_vec = to_pgvector(embed_query(client, query_text))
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
