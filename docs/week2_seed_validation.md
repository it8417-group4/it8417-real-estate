# S1 seed expansion: validation and delivery status

**Update, 24 December 2026: complete.** The expanded seed was loaded into Supabase on
17 November 2026 and checked there: 159 rows, 99 of 99 checks passed on two runs, and all
41 original rows were kept. The final counts are in `docs/schema_design.md`, section 8. The
bronze and staging counts match the expected values below (`docs/staging_contract.md`,
section 12). Everything after this paragraph is the original record of the local check, written before the load.

Assignment: Ammar (S1), Task 1 "Expand the seed data", BLOCKER due Tuesday
17 November 2026. Ownership and date come from the Week 2 Work Package pages
3-4 and 7, not the team dashboard. The historical handover supplies Week 1
context. The Week 2 package makes the pipeline diagram a separate task due
22 November, so it is outside this change.

**Status before the load (17 November): partially complete.** Implementation and local verification are
complete. The expanded seed has **not** been applied to Supabase. The group
count announcement and staging/gold integration remain unverified. Do not mark
the task done on the board on the strength of this local result.

## Real repository and source baseline

Continued the existing `it8417-group4/it8417-real-estate` checkout. The initial
local branch was clean at `a96f9a9`; fetched the team's main branch and created
`s1/seed-expand-2026-11-17` from `500293f`. No teammate changes were discarded.
The schema and Week 1 fixture files were unchanged between these revisions.
Reviewed the original scripts, verification exports, design, Git history,
data-path documentation and the actual staging contract at `58e8c70`.

In the authenticated group Supabase project `it8417-real-estate`, a read-only
query measured all eight table counts and full-row MD5 fingerprints. There
were 41 rows, and all eight fingerprints matched the committed Week 1 export
`docs/task3_verification_after.json`: 5 agents, 5 properties, 5 listings,
6 viewings, 5 realtors, 5 units, 5 prospects, 5 showings. No remote write was
performed. The browser control then stopped because its safety check could
not confidently determine the current URL; no alternate browser automation
was used to bypass that stop.

## Changes

- `sql/03_seed_expand.sql`: 118 deterministic, additive source rows, using the
  existing frozen schema and the same full-row collision policy as Week 1.
- `sql/03_verify_operational.sql`: 99 boolean assertions plus 31 informational
  catalog/key/fingerprint rows. Checks cover counts, every dirty category,
  planned/accidental matches, false-positive controls, descriptions, dates,
  original-row fingerprints, keys and five orphan relationships.
- `docs/schema_design.md`: section 6 records counts, IDs, all dirty cases and
  expected counts, duplicate manifests, controls and downstream expectations.
- `docs/decisions.md`: one S1-owned decision row; all teammate rows retained.
- This validation note records evidence and the remaining execution gate.

Expanded fixture: agents/realtors/prospects 15 each; properties/units/listings
18 each; viewings/showings 30 each; **159 rows** total. There are six physical
property pairs and four name-plus-identical-licence agent pairs. All 36
descriptions have three sentences. Source duplicates and raw dirty values stay
in PostgreSQL. No staging, gold, MongoDB, vector, app or diagram code changed.

## Executed local validation

Ran the actual PostgreSQL SQL and PL/pgSQL with PGlite 0.5.16, whose engine is
PostgreSQL 18.6/WASM. This is an isolated in-memory database; it uses no group
secrets and does not substitute for testing on Supabase's PostgreSQL instance.
The self-contained harness and machine-readable results are in the delivery
bundle's `validation/` and `evidence/` directories.

The original test command was `node .\work\pg-validation\verify-expansion.mjs`
from the Codex task workspace. To reproduce from the delivery bundle root:

```text
npm ci --prefix validation --ignore-scripts --no-audit --no-fund
node validation/verify-expansion.mjs <path-to-existing-repository>
```

| Check | Result |
|---|---|
| Original schema scripts execute on an empty isolated DB | PASS |
| Week 1 baseline verification | PASS: 35 assertions |
| Expansion executes with all constraints enabled | PASS: 118 rows added |
| Expanded read-only verifier | PASS: 99 assertions, zero failures |
| All original 41 full rows preserved | PASS |
| All 75 columns and every constraint unchanged | PASS |
| Re-run both original scripts plus expansion | PASS: identical 159-row snapshots and verification results |
| Invalid FK, invalid agency duration, duplicate email rejected | PASS: PostgreSQL 23503, 23514, 23505 |
| Existing different row at a new seed PK | PASS: collision rejected, whole transaction rolled back |
| Existing unique email collision | PASS: rejected, whole transaction rolled back |
| Added column simulating schema drift | PASS: rejected before source writes |
| Cross-source source-manifest matches | PASS: exactly 6 property pairs and 4 licensed agent pairs, zero extra/ambiguous matches |
| Similar address / same name with different licence controls | PASS: distinct |
| Dirty categories | PASS: all meet the documented minimum |
| `git diff --check` | PASS |
| Supabase expanded seed + verifier + rerun | NOT RUN: browser control stopped after baseline SELECT |
| Databricks staging and gold | NOT RUN: staging export absent from main at 500293f; S2/S3 integration is a separate dependency |
| Group count announcement / board completion | NOT DONE: remote acceptance gate remains open |

The ten harness scenarios cover the initial/repeat executions and deliberate
failure probes above. The failure probes run only in isolated disposable
databases. They are expected test rejections, not defects in the passing seed.

## Remaining execution gate

1. Review the feature branch. In the existing group Supabase SQL Editor, run
   the whole `sql/03_seed_expand.sql`; then run `sql/03_verify_operational.sql`
   with the result limit high enough for all 130 report rows. Every non-NULL
   `passed` value must be true. On a fresh DB, run 01 and 02 first; the existing
   group DB already has the unchanged 41-row baseline.
2. Run the expansion again and compare all eight fingerprints and counts from
   the verifier. If a statement fails, issue `ROLLBACK;`, inspect the cause and
   preserve existing data; do not remove the collision checks.
3. Ammar posts the **observed Supabase** counts in the group. A draft is supplied
   in the delivery bundle; it must not be sent claiming success before steps
   1-2 pass. No automatic team message was sent.
4. Ahmed reruns bronze and staging; he checks the six/four duplicate manifests
   and the source-derived expectation of 57 staged events. Sama checks gold
   fact count against actual staging. The old baseline count of 10 is not a
   target after expansion. S4 and S5 rerun their own import/embedding work.

Main was not merged, deployed or force-pushed. This task remains partly complete
until the remote load, rerun verification and group count announcement succeed.
