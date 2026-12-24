
# IT8417 — Free-Tier Wake-Up Check

**Owner:** Mohammed Mahmood (S4)

## 15 November 2026 — Initial Check

| Service | Status | Notes |
|---|---|---|
| Supabase | Healthy | Project resumed; PostgreSQL connection tested successfully |
| MongoDB Atlas | Working | IP access updated; connection and 5-property import verified |
| Databricks | Accessible | Free Edition workspace opened successfully |
| Streamlit Cloud | Partially working | App opens, but SUPABASE_POOLER_URL is missing from secrets |

## Issues and Follow-Up

- Informed Mohammed Sami (S5) about the missing Streamlit Supabase secret.
- Fixed: on 23 November the Home page read Supabase from the cloud (see the rechecks below).

## Scheduled Rechecks

- 16 November 2026 — Not documented. Completion not confirmed.
- 20 November 2026 — Not documented. Completion not confirmed.
- 2026-11-23 | Ahmed (S2) | Streamlit app awake; Home page 4/4 green: Supabase 18 rows, Databricks 18, MongoDB Atlas 18, pgvector 18
- 2026-11-27 | S2 Ahmed | 4/4 green (Supabase 1540 ms, Databricks 9229 ms, Mongo 2503 ms, pgvector 1345 ms) | done (Thu check run on Fri)
- 2026-11-29 | S2 Ahmed | 4/4 green (Supabase 1572 ms, Databricks 10654 ms, Mongo 2485 ms, pgvector 1335 ms) | done
- 2026-12-02 | S2 Ahmed | 4/4 green on the cloud URL Home page (PostgreSQL, Databricks, MongoDB, pgvector); nothing paused | done

## Weeks 4–5 rota

- 2026-12-02 (Wed) | S2 Ahmed | done (logged above)
- 2026-12-05 (Sat) | S2 Ahmed | planned; no result logged here
- 2026-12-08 (Tue) | S2 Ahmed | planned; no result logged here
- 2026-12-11 (Fri) | S2 Ahmed | planned; no result logged here
- 2026-12-22 (Tue) | S2 Ahmed | Supabase project found paused and resumed; Databricks SQL warehouse refused to start at 09:00 and answered again later the same morning; Home 4/4 green afterwards | done
- 2026-12-23 (Wed) | S2 Ahmed | Sidebar shows all four databases awake on every page; Sync now ran for the report figures (144 s and 137 s) | done
- 2026-12-24 (Thu) | S2 Ahmed | Sidebar shows all four databases awake; Sync now ran twice (181 s and 139 s) | done

Next: open the live app and run one search every 2 to 3 days until the viva (27 Dec 2026). Free Supabase projects pause when they are idle.
