# Week 3 — End-to-End Integration Test

**Project:** IT8417 Real Estate Listings
**Coordinator:** Mohammed Mahmood (S4)

## Integration Test Results

| Flow | Test | Result | Date | Tester |
|---|---|---|---|---|
| 1 | Add viewing and run Sync Now | Not tested | — | — |
| 2 | Re-run MongoDB property import | PASS | 25 Nov 2026 | Mohammed Mahmood (S4) |
| 3 | Add buyer comment and favourite | PASS | 25 Nov 2026 | Mohammed Mahmood (S4) |
| 4 | Run MongoDB to PostgreSQL sync-back | PASS | 27 Nov 2026 | Mohammed Mahmood(S4) |
| 5 | Verify pgvector property embeddings | Not tested | — | — |
| 6 | Run semantic property search | Not tested | — | — |
| 7 | Verify all Streamlit Cloud pages | Not tested | — | — |

## Evidence and Notes

Results will be recorded after testing.
Flow 1's live Sync Now test requires coordination with Sama (S3).
### Flow 2 — PostgreSQL to MongoDB

**Date:** 25 November 2026
**Tester:** Mohammed Mahmood (S4)
**Result:** PASS

- PostgreSQL properties: 18
- MongoDB matching documents: 18
- New documents inserted: 0
- Property 1001 comments preserved: 3
- Property 1001 average rating: 3.33
- Property 1001 favorites preserved: 3

**Commands tested:**
- `python mongodb/01_import.py`
- `python mongodb/05_aggregations.py`

**Conclusion:** The re-import preserved existing buyer
comments and favorites without creating duplicate documents.
### Flow 3 — MongoDB Buyer Comments and Favourites

**Date:** 25 November 2026
**Tester:** Mohammed Mahmood (S4)
**Result:** PASS

**Property tested:** 1018

| Metric | Before | After |
|---|---|---|
| Favorites | 1 | 2 |
| Comments | 0 | 1 |
| Average rating | No ratings | 5.0 / 5 |

**Test comment:**
- Buyer: S4 Integration Test
- Text: Flow 3 test - 25 Nov 2026
- Rating: 5

**Conclusion:** The deployed Streamlit Buyer Interest
dashboard successfully updated MongoDB Atlas.

**Cleanup:** PASS — Verified on 27 November 2026.

- Property 1018 favourites restored to 1.
- Property 1018 comments restored to 0.
- Test comment successfully removed.
- No remaining test data.