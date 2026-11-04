# Embedding model decision (S5)

Status: recommended, to be locked at the Week 1 review (Mon 2 Nov 2026). Changing the model later means re-embedding every row and altering the vector column dimension.

## Recommendation
gemini-embedding-001 at 1536 dimensions, L2-normalised.

## What was tested
vector/spike_local.py embeds 10 property descriptions (vector/descriptions.json) and the query "3-bedroom near the beach with a garden" with both models, then ranks by cosine similarity. Three descriptions (property_id 2, 5, 8) were written to match the query; the other seven are deliberately different (no garden, inland, city centre, etc.).

## Results
| | gemini-embedding-001 | all-MiniLM-L6-v2 |
|---|---|---|
| Dimensions | 1536 (reduced from 3072) | 384 |
| Top 3 | 5, 8, 2 | 5, 8, 6 |
| Intended matches found | 3 of 3 | 2 of 3 |
| Time for the test run | 1.80 s (network call) | 0.06 s, plus an 18.6 s one-off model load |

MiniLM ranked property 6 third (a five-bedroom inland villa described as far from the coast) and missed property 2 (a villa a short walk from the shoreline with a private lawn). Cosine scores are not comparable across models (Gemini 0.74 vs MiniLM 0.52 for the top hit), so only the rankings were compared.

## Normalisation
Gemini vectors at a reduced dimension (1536 instead of 3072) are not unit length, so they are L2-normalised in the script before storing. MiniLM vectors were normalised the same way.

## Cost, limits and deployment
- Cost: Gemini is used on the free tier with a key held in the group password vault; MiniLM is free and local.
- Rate limits: third-party summaries report about 100 requests/min and 1,000 requests/day on the free tier (TO VERIFY in AI Studio). Well above what the demo needs.
- Deployment: MiniLM would need sentence-transformers and PyTorch in the root requirements.txt, a heavy install on Streamlit Community Cloud (memory limit not checked). Gemini only needs the google-genai client library and the key in Streamlit secrets.
- Dimension fit: 1536 matches vector(1536) in the brief's Appendix H.

## Limitations
Small test (10 rows) with descriptions written to have clear matches, so it shows a difference but is not a benchmark. The scratch pgvector table test (cosine distance in SQL) is pending S1's Supabase project.

## Decision
Use gemini-embedding-001 at 1536 dimensions, L2-normalised, task type RETRIEVAL_DOCUMENT for stored descriptions and RETRIEVAL_QUERY for search queries.