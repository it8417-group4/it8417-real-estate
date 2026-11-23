# IT8417 report outline — Appendix H: Real Estate Listings

Outline owner and report editor: **Ammar (S1)**. Prepared **18 November 2026**.

This is the Week 2 Task 5 outline, not the final report or a claim that every build is finished. The Week 2 work package assigns this shared deliverable fully to Ammar (pp. 2, 5, 7), due Wednesday 18 November. Its acceptance criteria are: committed outline, every marking-scheme 8.1 criterion assigned to one owner and a notes file, target lengths, and a link shared in the team group chat.

The section leads below assemble the relevant contributions; database, code and viva ownership stays with the existing S1–S5 owners. This outline changes no database or integration contract. Sources: the original **IT8417 Group Project** brief, section **8.1** (pp. 3–4), the **Week 2 Work Package** (pp. 2, 5, 7), and the **Full Session Handover** (p. 4) for the inherited pipeline and division of work. Current repository artifacts take precedence over historical implementation snapshots; runtime claims need dated execution evidence.

## 1. Marking-scheme 8.1 coverage and ownership

Each row has exactly one accountable section lead and one canonical notes destination. Paths in this table are **planned author-owned notes files**; they are not claims that those files already exist. Leads gather contributions from the domain owners listed in section 2.

| Report section / 8.1 criterion | Marks | Section lead | Target words | Lead's notes file | Required content / evidence |
|---|---:|---|---:|---|---|
| 1. Objective & scope | 3 | Ammar (S1) | 250 | `docs/report_notes/S1_ammar.md` | Real-estate scenario, users, scope, four database roles and rationale for the chosen platforms. |
| 2. Database design & justification | 5 | Ammar (S1) | 1000 | `docs/report_notes/S1_ammar.md` | Both operational schemas, warehouse star, MongoDB documents and pgvector design; keys, constraints, grain, indexes and trade-offs, with each domain owner's contribution. |
| 3. ETL pipeline documentation | 6 | Ahmed (S2) | 800 | `docs/report_notes/S2_ahmed.md` | Extract/load/transform, typed cleansing, reconciliation, duplicate rules, at least two excluded columns per source table with reasons, refresh strategy and measured before/after counts. |
| 4. ERD comparison | 4 | Ahmed (S2) | 500 | `docs/report_notes/S2_ahmed.md` | Original operational and final warehouse ERDs, keys and relationships, changed grain/normalisation, what is retained or lost and why. |
| 5. Data pipelines & integration scenarios | 6 | Mohammed Mahmood (S4) | 700 | `docs/report_notes/S4_mahmood.md` | All seven flows in section 4 with real object names, owner, script, trigger, ID continuity and execution evidence; distinguish implemented flows from planned ones. |
| 6. Dashboard design & evidence | 3 | Mohammed Sami (S5) | 450 | `docs/report_notes/S5_sami.md` | Home and the five role pages, user interactions, dated screenshots and live/deployed evidence contributed by each page owner. |
| 7. Structure, clarity & referencing | 3 | Ammar (S1) | 200 | `docs/report_notes/S1_ammar.md` | Consistent terminology, captions, numbered figures, cross-references, conclusion/limitations and traceable references across the assembled report. |
| **Total** | **30** | — | **3900** | — | All seven criteria covered. |

The 3900-word total is an **editorial planning target**, not a word limit imposed by the brief. Figure captions, references and appendices may sit outside this target. Section 7 also applies to the whole report; its 200 words allow a short conclusion/limitations statement, not a substitute for editing all sections.

## 2. Author notes and contribution handoff

**Rule:** every student maintains their own weekly notes at `docs/report_notes/S#_name.md`, with screenshots in `docs/report_notes/img/`. Cover Week 1 and Week 2, then append dated updates. Each owner writes and commits their own content; the editor incorporates it without taking ownership of their implementation.

| Domain / contributor | Canonical notes destination (planned) | Contributions to the report |
|---|---|---|
| Operational PostgreSQL / Ammar (S1) | `docs/report_notes/S1_ammar.md` | Two schema designs and operational ERD; source differences, planted dirty cases, preserved IDs and seed verification; later CRUD/views and Operational-page evidence when actually delivered. Feeds sections 1–5 and 7. |
| Bronze and staging / Ahmed (S2) | `docs/report_notes/S2_ahmed.md` | Extraction, refresh strategy, cleansing, exclusions, canonical IDs, event deduplication, row counts, step logs and DQ tests; Data Quality page evidence. Feeds sections 2–6. |
| Warehouse, job and Sync now / Sama (S3) | `docs/report_notes/S3_sama.md` | Final star/ERD, fact grain and dimensions, analytical queries, job dependencies, Sync now and Warehouse-page results. Feeds sections 2–6. |
| MongoDB / Mohammed Mahmood (S4) | `docs/report_notes/S4_mahmood.md` | Import preserving IDs and user additions, extensions, CRUD, aggregation/index evidence, Buyer Interest page and eventual totals sync-back. Feeds sections 2, 5 and 6. |
| Vector and platform / Mohammed Sami (S5) | `docs/report_notes/S5_sami.md` | Embedding choice/dimensions/normalisation, index, similarity query plus relational enrichment, Semantic Search and Home evidence, deployment/access limitations. Feeds sections 1, 2, 5 and 6. |

Existing [S2 Week 1 notes](report_notes_s2.md) and [extraction screenshot](img/s2_extract_log.png) remain intact. Ahmed can consolidate them into his canonical file in his own weekly-notes task; do not delete or silently relocate them. Existing [S5 Home](report_notes/img/s5_home_checks.png) and [search](report_notes/img/s5_semantic_search_v2.png) screenshots remain available, but their owner must supply dates, captions and the run context before final report use.

The five canonical notes files are separate author deliverables, not empty stubs to be created on their behalf. Week 2 notes and each student's Week 2 Report PDF are due Sunday 22 November (20:00 for the PDF in WhatsApp). Their later completion does not block writing today's outline.

## 3. Section writing plan and artifact map

### 1 — Objective & scope

Explain agency and franchise listings, property viewings, buyer engagement and semantic discovery. Show why operational PostgreSQL, Databricks Warehouse, MongoDB and PostgreSQL + pgvector serve **four roles across three database platforms**. Explain what is demonstrated and list limitations; avoid claiming every integration is already deployed. Start from the [project README](../README.md).

### 2 — Database design & justification

- **Operational (S1; about 300 words):** compare `agency_listings` (`agent`, `property`, `listing`, `viewing`) and `franchise_office` (`realtor`, `unit`, `prospect`, `showing`), including different keys, normalisation, text fields and redundant/droppable columns. Use [schema design](schema_design.md), [operational ERD](erd_operational_v0.png) and the [agency](../sql/01_agency_listings.sql) / [franchise](../sql/02_franchise_office.sql) definitions.
- **Warehouse (S3; about 250 words):** explain event grain, measures, `fact_viewing`, `dim_property`, `dim_agent`, `dim_date`, `dim_office`, keys and source traceability. The [v0 sketch](star_v0.md) is a starting design, not a final implemented schema. Reconcile it with the [staging contract](staging_contract.md) and final S3 artifacts before claiming a build.
- **MongoDB (S4; about 225 words):** justify `property_interest`, `_id = property_id`, embedded comments/favorites and referenced `inspection_reports`; explain indexes using the [model and owner-recorded measurements](mongo_model.md).
- **Vector (S5; about 225 words):** explain `vector_store.property_embeddings`, relational property IDs, Gemini `gemini-embedding-001`, 1536 dimensions, L2 normalisation and document/query task types. Use the [embedding decision](embedding_decision.md), [agreed decisions](decisions.md) and [embedding script](../vector/01_embed_properties.py). Distinguish the early recommendation/test from the subsequently recorded team decision.

### 3 — ETL pipeline documentation

Use [data path / refresh strategy](data_path.md), [bronze extraction](../databricks/02_extract_bronze.py), [staging implementation](../databricks/02_staging.py) and [staging contract](staging_contract.md). Describe `real_estate.bronze` → `real_estate.staging` → the eventual gold build, with a reproducible run identifier and before/after counts per transformation.

Explain price/date/boolean parsing, invalid durations and missing values; normalised-address property matching; normalised-name **and licence** agent matching; canonical ID maps; agency business-duplicate event removal; unresolved/orphan handling. Show at least two excluded columns per source table and why exclusion helps the warehouse. Report `etl_step_log`, `dq_checks` and controlled negative tests separately from real source data. Refresh is the team's agreed full reload, not an invented incremental pipeline. Record secret **key names only**, never values.

### 4 — ERD comparison

Compare the existing [operational ERD](erd_operational_v0.png) with S3's final warehouse ERD when delivered. Explain two differently structured operational sources becoming conformed dimensions and an event fact; show source-to-canonical maps and column exclusion. Check fact rows against reconciled `stg_viewing`, rather than adding unclean source event counts. Final warehouse diagram/path and implemented gold schema remain **TBC by S3**. Do not present the v0 sketch as a completed comparison.

### 5 — Data pipelines & integration scenarios

Use the seven-flow checklist in section 4. For each flow provide a named source/target, executable path, manual/app/job trigger, identity rule, observed result and limitation. Include the end-to-end viewing → Sync now → analytical chart scenario only when it has actually run. Ammar's separate pipeline-diagram draft is due Sunday 22 November; this outline does not claim to deliver that task.

### 6 — Dashboard design & evidence

Explain the user journey through [Home](../app/Home.py), planned Operational page (S1), [Data Quality](../app/pages/2_Data_Quality.py) (S2), [Warehouse](../app/pages/3_Warehouse.py) / Sync now (S3), [Buyer Interest](../app/pages/4_Buyer_Interest.py) (S4) and [Semantic Search](../app/pages/5_Semantic_Search.py) (S5). Show meaningful interactions: schema comparison, quality counts, office filter/chart, comment/favorite submission and enriched similarity results. File presence alone does not establish that a page works on Streamlit Cloud. Each page owner supplies dated runtime screenshots and limitations; S5 assembles them.

### 7 — Structure, clarity & referencing

Ammar checks the whole report against the seven rubric rows and the four-role terminology. Keep code listings short and link the repository path plus commit. Give each diagram/screenshot a figure number, caption, date and author/run context; cite figures from the text. Reference the course brief, actual project decisions and official product/model documentation used by the relevant author, with access dates. Distinguish design rationale, observed results and unresolved limitations. Do not invent external citations or completed experiments.

## 4. Seven-flow evidence checklist for section 5

These are report evidence requests, not completion claims. Owners and named objects follow existing responsibilities; proposed or missing names stay TBC until their owner confirms them.

| Flow | Named source → target | Accountable flow owner | Existing source / trigger and evidence still needed |
|---|---|---|---|
| 1. PostgreSQL → Databricks | Eight tables in `agency_listings` / `franchise_office` → `real_estate.bronze` → `real_estate.staging` → gold (final namespace TBC by S3) | Ahmed (S2), extraction/staging lead | [Bronze](../databricks/02_extract_bronze.py), [staging](../databricks/02_staging.py); manual notebooks today, production bronze → staging → gold job configuration/evidence to be supplied by Sama. |
| 2. PostgreSQL → MongoDB import | `agency_listings.property` → MongoDB `property_interest`, `_id = property_id` | Mohammed Mahmood (S4) | [Import](../mongodb/01_import.py), manually run; capture counts and rerun preserving comments/favorites. |
| 3. MongoDB extension | `property_interest` comments/favorites and `inspection_reports` references | Mohammed Mahmood (S4) | [Extension](../mongodb/02_extend.py), [inspection reports](../mongodb/03_inspection_reports.py), [Buyer Interest](../app/pages/4_Buyer_Interest.py); capture insert/read/update and aggregation results. |
| 4. MongoDB → PostgreSQL totals | `property_interest` aggregation → proposed `agency_listings.property_interest_summary` (TBC) | Mohammed Mahmood (S4), sync-back writer | Planned, not implemented in the inspected main. Ammar owns the later target-table task; columns require S4 confirmation. Writer/trigger and actual upsert evidence remain TBC. |
| 5. PostgreSQL → pgvector | `agency_listings.property` descriptions → `vector_store.property_embeddings` | Mohammed Sami (S5) | [Embedding generation](../vector/01_embed_properties.py), manual script; dated population, vector normalisation and index evidence required. |
| 6. pgvector → relational enrichment | `vector_store.property_embeddings` similarity results → `agency_listings.property` metadata | Mohammed Sami (S5) | [Search](../vector/02_search.py), [semantic search](../vector/semantic_search.py), query/app trigger; show property IDs, ranking and enriched fields. |
| 7. All four roles → Streamlit | Operational PostgreSQL, Databricks, MongoDB, pgvector → Home and role pages | Mohammed Sami (S5), platform/report assembly lead | [App](../app/Home.py) and role pages in section 3; each owner demonstrates their live page. Full deployed journey, Operational page and production Sync now evidence remain to be supplied. |

## 5. Evidence baseline and remaining dependencies (18 November)

No live database was queried or changed to write this outline. Repository presence, earlier verified execution and another owner's recorded results are different evidence levels:

| Area | What the report may say now | What remains to verify / supply |
|---|---|---|
| S1 seed | Previously deployed and verified on 17 November: 159 rows (+118), all original 41 rows preserved, 99 assertions passed on both runs and identical table counts/fingerprints after rerun. Source counts: agency agent 15, property 18, listing 18, viewing 30; franchise realtor 15, unit 18, prospect 15, showing 30. See [seed](../sql/03_seed_expand.sql), [read-only verifier](../sql/03_verify_operational.sql) and the [dated completion discussion](https://it8417-team-dashboard.it8417-team-dashboard.workers.dev/#/task/w2-s1-t1). | These are earlier recorded results, not fresh query results. [Initial validation notes](week2_seed_validation.md) and the seed decision's old “pending” wording describe the pre-deployment state. Keep that chronology explicit; no seed rerun is required for this outline. |
| S2 bronze/staging | Scripts exist. The [contract](staging_contract.md), section 12, records an 18 November run: bronze 159 → 159, `stg_property` 30, `stg_agent` 26, `stg_viewing` 57, maps 36/30, excluded columns 16, and repeat-run equality. The [decision log](decisions.md) records secret-scope adoption. | These are S2-recorded runtime results, not independently executed here. Attach S2's run/log evidence. Contract still says **PROPOSED / awaiting Sama OK**; resolve sign-off and any v0/final naming or pricing differences with S3 before the final report. |
| S3 gold/job | [Star v0](star_v0.md), Warehouse page and test-job source exist. `docs/sync_now.md` is empty in the inspected baseline. | Final gold build, warehouse ERD, production job definition, Sync now documentation and live end-to-end evidence are not established by this inspection. Sama supplies them. |
| S4 MongoDB | Import, extension, CRUD, aggregation, indexes and Buyer Interest source exist; [model notes](mongo_model.md) record the owner's tests/measurements. | Owner supplies dated runtime/deployed evidence and later sync-back integration. Source presence and owner notes alone do not verify current Atlas state. |
| S5 vector/app | Embedding/search source, model decisions and existing screenshots are present. | Owner confirms current embedding coverage/index, query enrichment, deployed interactions, screenshot dates and captions. No fresh vector/deployment test was run for this outline. |

Missing future evidence does not prevent delivery of this outline. It prevents claiming the **final report, gold pipeline, every dashboard page or all seven integrations** are complete. Do not mark those other tasks complete from this document.

## 6. Collection, review and delivery checklist

- Every student appends their weekly notes to their canonical path and commits their own work, with at least one captioned screenshot in `docs/report_notes/img/`. Suggested image name: `S#_YYYY-MM-DD_topic.png`; retain existing images and reference their actual paths.
- Notes should include decisions and rationale, exact script/table/page names, commit, date/run ID, commands or actions performed, actual counts/results, limitations and next dependency. Record failures and historical results honestly. Redact credentials, tokens and connection strings from text and screenshots.
- Domain owners confirm their technical content; section leads assemble it; Ammar checks consistency and all 30 rubric marks. Keep final star names/grain, staging contract, sync-back columns and model settings aligned with owner-confirmed contracts.
- Today's outline handoff: commit `docs/report_outline.md` to shared `main`, verify the remote file, then share its GitHub link in the team group chat. A task-discussion update records delivery evidence; it is not a claim that the separate group-chat sharing has occurred.
- Canonical notes, Week 2 individual PDFs, the pipeline diagram draft and final-report assembly retain their own deadlines and owners. The outline alone does not deliver them.
