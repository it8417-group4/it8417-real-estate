# Embedding model decision (S5)

Status: **all-MiniLM-L6-v2, 384 dimensions, run locally** (changed in Week 4, 2 Dec 2026, following tutor feedback). It replaces the Week 1 choice, kept at the end of this file as history.

## Decision
`sentence-transformers/all-MiniLM-L6-v2`, 384 dimensions, L2-normalised (`normalize_embeddings=True`), cosine distance (`<=>`) with an HNSW `vector_cosine_ops` index.

- **Why:** the tutor asked for a local model instead of an external embedding API. No text leaves our own code, and there is no API key, quota or network call per search.
- **One model, one mode:** descriptions and queries are embedded by the same function (`embed()` in `vector/semantic_search.py`). MiniLM has no separate document and query task types.
- **Local means local inference:** the weights (about 90 MB) are downloaded from Hugging Face once, when the model first loads on a machine.

## Changing the table
The stored 1536-dimension vectors cannot be converted, so `python vector/01_embed_properties.py --rebuild` clears them, changes the column to `vector(384)`, embeds every description again and rebuilds the index in one transaction: if any step fails, the old table is left as it was. Without `--rebuild` the script refuses to run on a column of the wrong size. A normal run now compares the model as well as the description hash, because a hash alone would have skipped every row after the model change.

## Check on our own descriptions (18 rows, 2 Dec 2026)
| Query | Top 3 (cosine similarity) |
|---|---|
| 3-bedroom near the beach with a garden | 1006 (0.634), 1018 (0.627), 1014 (0.578) |
| 2-bedroom flat in the city with parking | 1001 (0.509), 1017 (0.485), 1006 (0.482) |

- 1018 is the 3-bedroom villa near the beach with a private garden; 1006 is a 3-bedroom seafront apartment without one, and it ranks just above.
- For the second query the first result is right (2-bedroom, Seef, parking), but 1017 has one bedroom and 1006 has three.
- Longest description: 48 tokens, below the model's limit of 256, so nothing is cut off.
- Embedding a query takes about 8 ms on a laptop CPU.

## Limitations
- The model compares meaning; it does not filter. A bedroom count or a missing feature lowers the score but does not exclude a property.
- In the Week 1 test below, MiniLM found 2 of the 3 intended matches and Gemini found 3, so the change trades some quality for a local model with no external dependency.
- 18 rows show examples, not a benchmark.
- Memory: the model and PyTorch bring one process to about 590 MB (measured on Windows), so the page loads the model once for all users (`st.cache_resource`) and `requirements.txt` installs CPU-only PyTorch on Linux.

---

## History: Week 1 decision (replaced on 2 Dec 2026)

Status: recommended, to be locked at the Week 1 review (Mon 2 Nov 2026). Changing the model later means re-embedding every row and altering the vector column dimension.

### Recommendation
gemini-embedding-001 at 1536 dimensions, L2-normalised.

### What was tested
vector/spike_local.py embeds 10 property descriptions (vector/descriptions.json) and the query "3-bedroom near the beach with a garden" with both models, then ranks by cosine similarity. Three descriptions (property_id 2, 5, 8) were written to match the query; the other seven are deliberately different (no garden, inland, city centre, etc.).

### Results
| | gemini-embedding-001 | all-MiniLM-L6-v2 |
|---|---|---|
| Dimensions | 1536 (reduced from 3072) | 384 |
| Top 3 | 5, 8, 2 | 5, 8, 6 |
| Intended matches found | 3 of 3 | 2 of 3 |
| Time for the test run | 1.80 s (network call) | 0.06 s, plus an 18.6 s one-off model load |

MiniLM ranked property 6 third (a five-bedroom inland villa described as far from the coast) and missed property 2 (a villa a short walk from the shoreline with a private lawn). Cosine scores are not comparable across models (Gemini 0.74 vs MiniLM 0.52 for the top hit), so only the rankings were compared.

### Normalisation
Gemini vectors at a reduced dimension (1536 instead of 3072) are not unit length, so they are L2-normalised in the script before storing. MiniLM vectors were normalised the same way.

### Cost, limits and deployment
- Cost: Gemini is used on the free tier with a key held in the group password vault; MiniLM is free and local.
- Rate limits: third-party summaries report about 100 requests/min and 1,000 requests/day on the free tier (not checked further, because the project no longer uses this API). Well above what the demo needs.
- Deployment: MiniLM would need sentence-transformers and PyTorch in the root requirements.txt, a heavy install on Streamlit Community Cloud (memory limit not checked). Gemini only needs the google-genai client library and the key in Streamlit secrets.
- Dimension fit: 1536 matches vector(1536) in the brief's Appendix H.

### Limitations
Small test (10 rows) with descriptions written to have clear matches, so it shows a difference but is not a benchmark. Cosine distance in SQL was tested later on the real table (`docs/integration_test.md`, Flows 5 and 6).

### Decision
Use gemini-embedding-001 at 1536 dimensions, L2-normalised, task type RETRIEVAL_DOCUMENT for stored descriptions and RETRIEVAL_QUERY for search queries.