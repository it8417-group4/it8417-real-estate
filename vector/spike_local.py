# Embedding comparison spike: Gemini (cloud, 1536 dims) vs all-MiniLM-L6-v2 (local, 384 dims).
# Both models embed the same 10 property descriptions, then we rank them against one query
# using cosine similarity and compare the top 3 results and the time taken.
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types
from sentence_transformers import SentenceTransformer

QUERY = "3-bedroom near the beach with a garden"
GEMINI_MODEL = "gemini-embedding-001"
GEMINI_DIMS = 1536
LOCAL_MODEL = "all-MiniLM-L6-v2"
TOP_K = 3

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent


def l2_normalise(vectors):
    # Scale each row to length 1. Gemini's reduced-dimension vectors are not unit length,
    # and once every vector has length 1, cosine similarity is just a dot product.
    vectors = np.asarray(vectors, dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def top_matches(query_vec, doc_vecs, property_ids, k=TOP_K):
    # Cosine similarity of unit vectors = dot product. One matrix multiply scores all documents.
    scores = doc_vecs @ query_vec
    best = np.argsort(scores)[::-1][:k]  # indices of the k highest scores, best first
    return [(property_ids[i], float(scores[i])) for i in best]


def report(name, dims, seconds, matches):
    print(f"\n=== {name} ===")
    print(f"Vector dimension: {dims}")
    print(f"Time taken: {seconds:.2f} s")
    print(f"Top {TOP_K} for query: '{QUERY}'")
    for rank, (pid, score) in enumerate(matches, start=1):
        print(f"  {rank}. property_id={pid}  cosine={score:.4f}")


def main():
    # Step 1: load the descriptions and keep ids in the same order as the texts.
    with open(HERE / "descriptions.json", encoding="utf-8") as f:
        items = json.load(f)
    property_ids = [item["property_id"] for item in items]
    texts = [item["description"] for item in items]

    # Step 2: read the API key from the .env in the repo root. It is never printed or logged.
    load_dotenv(REPO_ROOT / ".env")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        sys.exit("GEMINI_API_KEY not found. Add it to the .env file in the repo root.")

    # Step 3: Gemini embeddings. Documents and the query use different task types so the
    # model optimises each side of the search (RETRIEVAL_DOCUMENT vs RETRIEVAL_QUERY).
    client = genai.Client(api_key=api_key)
    start = time.perf_counter()
    doc_response = client.models.embed_content(
        model=GEMINI_MODEL,
        contents=texts,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_DOCUMENT", output_dimensionality=GEMINI_DIMS
        ),
    )
    query_response = client.models.embed_content(
        model=GEMINI_MODEL,
        contents=[QUERY],
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY", output_dimensionality=GEMINI_DIMS
        ),
    )
    gemini_docs = l2_normalise([e.values for e in doc_response.embeddings])
    gemini_query = l2_normalise([query_response.embeddings[0].values])[0]
    gemini_seconds = time.perf_counter() - start

    # Step 4: rank the documents for the Gemini vectors and print the result.
    report(
        f"Gemini ({GEMINI_MODEL})",
        gemini_docs.shape[1],
        gemini_seconds,
        top_matches(gemini_query, gemini_docs, property_ids),
    )

    # Step 5: local embeddings. The model runs on this machine, so there is no API call.
    # Loading the model (first run downloads it) is timed separately from encoding.
    load_start = time.perf_counter()
    local_model = SentenceTransformer(LOCAL_MODEL)
    load_seconds = time.perf_counter() - load_start

    start = time.perf_counter()
    local_docs = l2_normalise(local_model.encode(texts))
    local_query = l2_normalise(local_model.encode([QUERY]))[0]
    local_seconds = time.perf_counter() - start

    # Step 6: rank with the same cosine method so the two models are compared fairly.
    report(
        f"Local ({LOCAL_MODEL})",
        local_docs.shape[1],
        local_seconds,
        top_matches(local_query, local_docs, property_ids),
    )
    print(f"(Local model load time, not included above: {load_seconds:.2f} s)")


if __name__ == "__main__":
    main()
