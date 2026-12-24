# S1 Week 4 editor log (Ammar)

Formatting, numbering, captions, typos, reference-run dates and citation letters fixed by the report editor; content issues go to owners as comments.

Report editor: Ammar (S1). Shared document: IT8417_Report_Draft.docx (Word for the web). Times are Bahrain (UTC+3).

## Reference-run date (Mon 30 Nov 2026)

The reference run of sama_sync_now is run 1053638527435998 on Mon 23 Nov 2026 (docs/sync_now.md, "Reference run"). Every dated mention of it now gives 23 Nov 2026 and the run ID. Mentions that only say "the reference run" point back to these and were left as they are. Other 24 Nov dates in the report are different events (figure captures, the live Sync now test of 24–25 Nov, the 24 Nov count check, decisions) and were kept.

| Date | Section | What changed | Old → new |
|---|---|---|---|
| 30 Nov 2026 | How to use this template, Conventions | Run ID and year added to the reference-run date | "(Mon 23 Nov)" → "(Mon 23 Nov 2026, run 1053638527435998)" |
| 30 Nov 2026 | 3 ETL pipeline documentation, guidance box | Wrong reference-run date corrected | "on Tue 24 Nov" → "on Mon 23 Nov 2026, run 1053638527435998" |
| 30 Nov 2026 | 3 ETL pipeline documentation, introduction (Ahmed) | Run ID added after the date | "on 23 November 2026." → "on 23 November 2026 (run 1053638527435998)." |

Changes in my own parts on the same day: Table 2 caption "(reference run 1053638527435998, 23 Nov 2026; verified 24 Nov 2026 12:55)" → "(reference run, 23 Nov 2026, run 1053638527435998)"; section 2.1 "In the 23 November reference run," → "In the reference run of 23 Nov 2026 (run 1053638527435998),". In the repository, docs/schema_design.md section 8 now dates the reference run Mon 23 Nov 2026 (run 1053638527435998) instead of Tue 24 Nov.

Checked with a fresh snapshot of the document, 30 Nov 2026 08:50: no "Tue 24" left; Table 3, Table 6, 3.7 and section 7 already gave 23 Nov 2026 and the run ID.

## Mon 30 Nov – draft v1

Draft v1 of the report is the shared document exported as IT8417_Report_Draft_v1.pdf, with this list as page 1. It was built from the Week 3 editor log, a report check of a fresh snapshot of the shared document (Mon 30 Nov 23:47) and the Week 4 Work Package (page 1 and each owner's Week 4 tasks). Due dates are the package dates.

Status at 23:47: 4,073 words of body text · figures 32/38 · tables 11/12 complete · 21 open comments · 33 placeholders.

| Owner | Missing or wrong item | Where | Due (package) |
|---|---|---|---|
| S1 Ammar | Section 1 and Table 1 still name gemini-embedding-001 / 1536 | 1, Table 1 | Sat 5 Dec 20:00 |
| S1 Ammar | Figure 25, docs/pipeline_flows.md: gemini-embedding-001 / 1536 | 5.1, Fig. 25 | Sat 5 Dec 20:00 |
| S1 Ammar | Figures 29–30 to retake after redesign; 6.2: one TEST viewing | 6.2, Fig. 29–30 | Fri 4 Dec |
| S1 Ammar | Section 7 at 319 words (target 200–300) | 7 | Sat 5 Dec 20:00 |
| S1 Ammar | Sort references (APA 7th); Databricks (2026) ×3 need a–c letters | 8 | Fri 4 Dec |
| S1 Ammar | Uncited entries: Bahrain Polytechnic (editor note), Apache (2026) | 8 | Fri 4 Dec |
| S1 Ammar | Stray Consolas font runs in body text | 3.1–3.5 | Sun 6 Dec 18:00 |
| S1 Ammar | Final copy: 30 guidance boxes, how-to, legend, checklist removed | whole report | Sun 6 Dec 18:00 |
| S2 Ahmed | Figure 31 to retake after redesign; 6.3 text to match the page | 6.3, Fig. 31 | Fri 4 Dec |
| S2 Ahmed | Two sentences on design and charts to Mohammed Sami for 6.1 | 6.1 | Fri 4 Dec |
| S2 Ahmed | 3 open comments: Table 3 labels, section 4 lost items, 6.3 length | 3.3, 4, 6.3 | Sat 5 Dec 20:00 |
| S3 Sama | Cite Figures 4–6; remove loose "A:/B:/C:" lines above Figure 6 | 2.2 | Wed 2 Dec |
| S3 Sama | 3.6–3.9 at 446 words (target 300–400) | 3.6–3.9 | Wed 2 Dec |
| S3 Sama | 6.4 at 116 words (about 90); loose "A:/B:" lines above Figure 34 | 6.4 | Wed 2 Dec |
| S3 Sama | 6.4 names viewing 4031, Figure 30 shows 4032: one ID (D11) | 6.4 | Wed 2 Dec |
| S3 Sama | Figures 32–34 to retake after redesign | 6.4, Fig. 32–34 | Fri 4 Dec |
| S3 Sama | 1 open comment on Table 6 (its values now match) | 3.7, Table 6 | Sat 5 Dec 20:00 |
| S4 Mohammed Mahmood | 2.3 empty (0 of about 225 words) | 2.3 | Tue 1 Dec 20:00 |
| S4 Mohammed Mahmood | Figures 7–10 missing (placeholder boxes; captions say [date]) | 2.3, Fig. 7–10 | Tue 1 Dec 20:00 |
| S4 Mohammed Mahmood | 5.2 and 5.3 empty; section 5 at 134 of 600–750 words | 5.2, 5.3 | Tue 1 Dec 20:00 |
| S4 Mohammed Mahmood | Table 9: 21 empty "[ ]" cells (Result, Date, Tester) | 5.3, Table 9 | Tue 1 Dec 20:00 |
| S4 Mohammed Mahmood | Tables 8–9 and Figures 26–27 not cited in the text | 5 | Tue 1 Dec 20:00 |
| S4 Mohammed Mahmood | 6.5 empty (0 of about 80 words) | 6.5 | Tue 1 Dec |
| S4 Mohammed Mahmood | Figures 35–36 missing; take them after the redesign | 6.5, Fig. 35–36 | Fri 4 Dec |
| S4 Mohammed Mahmood | Section 7 MongoDB bullet, section 8 references: placeholders | 7, 8 | Wed 2 Dec |
| S4 Mohammed Mahmood | 14 open comments | 2.3, 5, 6.5, 7 | Wed 2 Dec |
| S5 Mohammed Sami | 2.4 still names gemini-embedding-001, 1,536 and RETRIEVAL_* | 2.4 | Wed 2 Dec |
| S5 Mohammed Sami | Figures 11–14 to retake for MiniLM (captions 11–12 say 1536) | 2.4, Fig. 11–14 | Wed 2 Dec |
| S5 Mohammed Sami | GEMINI_API_KEY in 6.1 and "Gemini quota" in 6.6 | 6.1, 6.6 | Wed 2 Dec |
| S5 Mohammed Sami | Section 8: Gemini entry out; sentence-transformers, model card in | 8 | Wed 2 Dec |
| S5 Mohammed Sami | Add Ahmed's design sentences to 6.1 (6.1 + 6.6: 233 of 200–250) | 6.1 | Fri 4 Dec |
| S5 Mohammed Sami | Figures 28 and 37 to retake after redesign | Fig. 28, 37 | Fri 4 Dec |
| S5 Mohammed Sami | Table B1 and Figure 38 to recount after the freeze | App. B | Fri 4 Dec |
| S5 Mohammed Sami | 3 open comments | 6.6, App. A–B | Sat 5 Dec 20:00 |

35 items: S1 9, S2 3, S3 6, S4 9, S5 8. Whole team: app figures only after Ahmed's "screenshots ready" (by Thu 3 Dec 23:59); content complete Fri 4 Dec 20:00; 0 open comments Sat 5 Dec 20:00; final PDF Sun 6 Dec 18:00.

Decision D12: the draft v1 missing-items list is page 1 of the PDF and this section of the editor log on main, not text added to the shared document, so every owner sees what is left without anything being written under their headings.

## References (Sun 6 Dec 2026)

Section 8 was checked against every in-text citation in a fresh snapshot of the shared document (6 Dec 2026, 01:52). The rule is one citation, one entry: an entry nobody cites is removed after the Fri 4 Dec 18:00 deadline. Section 8 now has 10 entries in APA 7th style. They are in alphabetical order, ignoring "The". The hanging indent is kept and titles are in italics. The only same-author, same-year pair is the two PostgreSQL pages, which 2.1 already cites as (n.d.-a) and (n.d.-b), so no in-text citation changed. Every URL loaded on 6 Dec 2026 and its page title matched.

| Date | Section | What changed | Old → new |
|---|---|---|---|
| 6 Dec 2026 | 8 References, course brief entry | Editor note deleted | "… [Unpublished course brief]. (Check the wording against the brief before submission.)" → "… [Unpublished course brief]." |
| 6 Dec 2026 | 8 References, Databricks medallion entry | Site name added (template pattern) | "… architecture? Retrieved November 24, 2026, …" → "… architecture? Databricks documentation. Retrieved November 24, 2026, …" |
| 6 Dec 2026 | 8 References, both PostgreSQL entries | Site name taken out of brackets (template pattern) | "5.5. Constraints (PostgreSQL 17 documentation)." → "5.5. Constraints. PostgreSQL 17 documentation." (the same for "3.4. Transactions") |
| 6 Dec 2026 | 8 References, all entries | Titles set in italics (APA 7th) | plain → italic. For Reimers & Gurevych the proceedings title is italic. "[Model card]" and "[Unpublished course brief]" stay plain. |
| 6 Dec 2026 | 8 References | Uncited entries removed | MongoDB, Inc. (n.d.) "CRUD operations", "Explain results", "Indexes", "Transform your data with aggregation"; Databricks (2026) "Query PostgreSQL with Databricks", "Secret management"; The Apache Software Foundation (2026) "Spark SQL built-in functions" → removed |
| 6 Dec 2026 | 8 References | Placeholder and empty line removed | "[Reference added by its owner]" → – |

Why the Databricks and MongoDB pages counted as uncited: section 1's "(Databricks, 2026)" is about the bronze, staging and gold layers, which is the medallion page. Its "(MongoDB, Inc., n.d.)" is about embedding comments per property, which is the data modeling page. No other section cites Databricks, MongoDB or Apache Spark.

A removed entry comes back once its owner cites it in their own section. The letters then follow the titles: Databricks 2026a–c and MongoDB n.d.-a–e, with section 1's citations changed to match. The removed entries, word for word:

- Databricks. (2026). Query PostgreSQL with Databricks. Databricks documentation. Retrieved November 25, 2026, from https://docs.databricks.com/aws/en/connect/external-systems/postgresql
- Databricks. (2026). Secret management. Databricks documentation. Retrieved November 25, 2026, from https://docs.databricks.com/aws/en/security/secrets/
- MongoDB, Inc. (n.d.). CRUD operations. MongoDB Docs. Retrieved December 2, 2026, from https://www.mongodb.com/docs/languages/python/pymongo-driver/current/crud/
- MongoDB, Inc. (n.d.). Explain results. MongoDB Docs. Retrieved December 2, 2026, from https://www.mongodb.com/docs/manual/reference/explain-results/
- MongoDB, Inc. (n.d.). Indexes. MongoDB Docs. Retrieved December 2, 2026, from https://www.mongodb.com/docs/languages/python/pymongo-driver/current/indexes/
- MongoDB, Inc. (n.d.). Transform your data with aggregation. MongoDB Docs. Retrieved December 2, 2026, from https://www.mongodb.com/docs/languages/python/pymongo-driver/current/aggregation/
- The Apache Software Foundation. (2026). Spark SQL built-in functions. Apache Spark documentation. Retrieved November 25, 2026, from https://spark.apache.org/docs/latest/api/sql/index.html

Checked with the report check on that snapshot (6 Dec 2026, 01:53): 10 in-text citations and 10 entries. No citation is missing an entry, and no same-author, same-year pair is missing its letters. No placeholder, editor note or Gemini entry is left in section 8.

## Sat 5 Dec – second consistency pass

Run on Sun 6 Dec 2026, 02:47–06:10 (Bahrain), after the Saturday slot was missed, so the comments to owners are due Sun 6 Dec 12:00 instead of Sat 5 Dec 20:00. Snapshots of the shared document, each checked with the report check: 6 Dec 02:59 (before), 03:35 (after the editor fixes), 03:52 (after the first 12 comments) and 06:00 (after the last comment). Repository: main at 5c74c27.

### What was checked

- Headings 1–8 and the appendices in order; Figures 1–38 and Tables 1–10, A1 and B1 in order, each with its caption and each cited in the text.
- Every caption ends with its capture date; each figure image compared with the image files on main.
- British English, spacing, punctuation and stray Markdown in the body text.
- Named objects against Table 1 and the repository, and the Week 4 names: all-MiniLM-L6-v2, 384 dimensions, run 1053638527435998, 23 Nov 2026.
- Words per section against the guidance boxes, and the body total.
- Tables 2, 3 and 6 against the reference run (expected.json, docs/sync_now.md): Table 2 nine values match; Table 6 three values and 17 context values match; Table 3 matches the run and now uses the step names of real_estate.staging.etl_step_log.
- The pgvector facts against the live database (read only, 6 Dec 02:55): 18 rows, 384 dimensions, norm 1.0000, model all-MiniLM-L6-v2, HNSW index with vector_cosine_ops.

### Fixes by type

28 lines in the edit table below: 27 editor fixes in other owners' sections and one change to my own Figure 25.

| Type | Lines | What |
|---|---|---|
| Stray Markdown | 4 | 63 code marks (backticks; 2.3: 29, 5.2: 34), one bold pair, one "## 5.2 Flows 1–7" line |
| Paragraph style and alignment | 8 | 16 body paragraphs in 5.2; captions of Figures 9, 10, 31, 32 and 36; picture paragraphs of Figures 10 and 27; alignment of the Figure 26 and 27 captions |
| Empty paragraphs | 1 | 24 removed in 5.2 |
| Captions | 2 | Figure 9 capture date moved to the end; Figure 25 new image and date (my own figure) |
| Figure reference | 1 | "the figures 35 and 36" in 6.5 |
| Typos, spacing and punctuation | 7 | 2.3, 5.1, 5.2, Table 9 |
| British spelling | 5 | favoured, favourites, synchronisation, synchronised (5.2, 5.3, 7) |

### Comments to owners (counts only)

| Owner | New this pass | Resolved this pass (mine, fix checked in the text) | Open at 06:00 |
|---|---|---|---|
| Ammar (S1) | 0 | 0 | 0 |
| Ahmed (S2) | 0 | 2 | 0 |
| Sama (S3) | 2 | 1 | 2 |
| Mohammed Mahmood (S4) | 11 | 0 | 11 |
| Mohammed Sami (S5) | 0 | 0 | 0 |
| Total | 13 | 3 | 13 |

All 13 new comments are due Sun 6 Dec 12:00. Two items are in the repository, not in the document, so they go to their owners by message only: Ahmed (S2), the Sat 5 free-tier check in docs/keep_awake.md; Mohammed Sami (S5), a dated record that the exposed Databricks token was revoked and replaced (no token value).

### Definition of finished (Section 4 of the Week 4 plan), 6 Dec 06:00

| # | Item | Where it stands | Owner, due |
|---|---|---|---|
| 1 | Every section filled and within target; body about 4,000–4,500 words; no placeholders | Not yet. Section 5 has 885 words (600–750) and 6.5 has 98 (68–92): comments to Mohammed Mahmood. Section 7 has 350 (200–300): my trim of the conclusion is waiting for approval. 6.4 still holds eight bracket placeholders: comment to Sama. Every other section is within its range. Body total 5,131; with 5, 6.5 and 7 cut to their upper limits it is about 4,940, so the total needs cuts towards the middle of each range or a team decision on Sun 6. | Mohammed Mahmood, Sama, Ammar · Sun 6 12:00 |
| 2 | 38/38 figures, captions end with the capture date; app figures retaken after the redesign | Not yet. 38/38 figures with dated captions. Figures 32–34 are still the Week 3 images (24–25 Nov); the 4 Dec retakes are on main (33da04d): comment to Sama. Figures 28–31 and 35–37 were captured 3–6 Dec, after "screenshots ready" (Thu 3). | Sama · Sun 6 12:00 |
| 3 | 12 tables complete; Tables 2, 3 and 6 match run 1053638527435998 (23 Nov 2026) | Ticked. 12/12 complete; values as under "What was checked". | – |
| 4 | 0 open comments | Not yet. 13 open: Mohammed Mahmood 11, Sama 2. | owners · Sun 6 12:00 |
| 5 | References clean | Ticked (6 Dec 01:53, section "References" above): 10 entries, every citation matched, letters correct, no Gemini entry, no editor note. | – |
| 6 | Cover complete | Cover ticked (five IDs, tutor, submission date). | Ammar · Sun 6 12:00 |
| 7 | Guidance boxes, How-to page, legend and checklist removed; contents updated; final PDF and .docx | Open (Task 7): 30 guidance boxes and the working pages are still in. | Ammar · Sun 6 18:00 |
| 8 | README final | Ticked: README.md on main has no TBC, TODO, gemini or 1536. | – |
| 9 | Gold build is source; the job passes run_id = {{job.run_id}} | Ticked: databricks/03_gold_star.sql is the Databricks SQL source since 1 Dec (50aeea6), replacing the JSON export 03_gold_star.py; databricks/job_sync_now.json passes {{job.run_id}} to all three tasks. | – |
| 10 | Cloud app redesigned; Semantic Search works with MiniLM (384 dimensions, 18 rows) | Ticked apart from Figures 32–34 (item 2): "screenshots ready" is Done on Team Trail (Thu 3); live database 6 Dec 02:55: 18 rows, 384 dimensions, model all-MiniLM-L6-v2. | – |
| 11 | Tutor access tested from a clean private window | Ticked: docs/decisions.md line of 5 Dec 2026. | – |
| 12 | Exposed Databricks token revoked and replaced; free tiers awake (Wed 2, Sat 5 checks logged) | Not yet. docs/keep_awake.md logs Wed 2 as done, but Sat 5 is still "planned"; the repository has no dated record of the token being revoked and replaced. | Ahmed (Sat 5 line), Mohammed Sami (token record) · Sun 6 12:00 |
| 13 | Table B1 and Figure 38 recounted after the freeze; five Week 4 Report PDFs by Sun 6 20:00 | B1 and Figure 38 ticked (recounted 5 Dec). The five Week 4 Report PDFs are due Sun 6 20:00. | each member · Sun 6 20:00 |

### Edits

| Date | Section | What changed | Old → new |
|---|---|---|---|
| 6 Dec 2026 | 2.3 (Mohammed Mahmood) | Markdown code marks removed (29) | "\`mongodb/01_import.py\`", "\`$push\`", "\`favorites_desc_id_asc\`" and the other names → the same names in plain text, as in the rest of the report |
| 6 Dec 2026 | 5.2 (Mohammed Mahmood) | Markdown code marks removed (34) | "\`agency_listings\`", "\`mongodb/07_sync_back.py\`" and the other names → plain text |
| 6 Dec 2026 | 5.2 | Markdown bold marks removed | "\*\*Flow 6 — Semantic Search\*\*" → "Flow 6 — Semantic Search" |
| 6 Dec 2026 | 5.2 | Stray Markdown heading line under the real heading deleted | "## 5.2 Flows 1–7" → – |
| 6 Dec 2026 | 5.2 | 16 body paragraphs restyled | Caption, centred → Normal, left |
| 6 Dec 2026 | 5.2 | Empty paragraphs removed | 24 (19 between the flow paragraphs and after Table 8, 5 above Figure 27) → – |
| 6 Dec 2026 | 5.2 | Figure 27 picture paragraph restyled | Caption → Normal |
| 6 Dec 2026 | 5.2 | Figure 26 and Figure 27 captions aligned like every other caption | centred → left |
| 6 Dec 2026 | 2.3 | Figure 9 caption restyled | Normal → Caption |
| 6 Dec 2026 | 2.3 | Figure 10 caption and its picture paragraph restyled (both showed in the headings list) | Heading 2 → Caption; Heading 2 → Normal |
| 6 Dec 2026 | 6.3 (Ahmed) | Figure 31 caption restyled | Normal → Caption |
| 6 Dec 2026 | 6.4 (Sama) | Figure 32 caption restyled | Normal → Caption |
| 6 Dec 2026 | 6.5 (Mohammed Mahmood) | Figure 36 caption restyled (showed in the headings list) | Heading 2 → Caption |
| 6 Dec 2026 | 2.3 | Figure 9 caption: capture date moved to the end | "… (c) IXSCAN execution plan captured on 1 Dec 2026, and (d) earlier collection scan and indexed execution comparison." → "… (c) IXSCAN execution plan, and (d) earlier collection scan and indexed execution comparison from 18 Nov 2026 (captured 1 Dec 2026)." |
| 6 Dec 2026 | 5.1 (my own figure) | Figure 25 image replaced with S1_2026-12-06_fig25_pipeline.png (5c74c27); caption date | "(captured 25 Nov 2026)" → "(captured 6 Dec 2026)" |
| 6 Dec 2026 | 6.5 | Figure reference | "are shown in the figures 35 and 36" → "are shown in Figures 35 and 36" |
| 6 Dec 2026 | 2.3 | Stray number beside the Figure 9 image removed | "6.5" → – |
| 6 Dec 2026 | 5.1 | Missing space | "to the MongoDB andFlow 3 extends" → "to the MongoDB and Flow 3 extends" |
| 6 Dec 2026 | 5.1 | Missing space | "prices and agents.These data sources" → "prices and agents. These data sources" |
| 6 Dec 2026 | 5.2 | Sentence typed twice | "Use Flow 1 to connect to Databricks from PostgreSQL.Use Flow 1 to connect to Databricks from PostgreSQL." → "Use Flow 1 to connect to Databricks from PostgreSQL." |
| 6 Dec 2026 | 5.2 | Double full stop | "This test data was then deleted.." → "This test data was then deleted." |
| 6 Dec 2026 | 5.2 | Capital letter | "postgreSQL property_id is kept as MongoDB _id" → "PostgreSQL property_id is kept as MongoDB _id" |
| 6 Dec 2026 | 5.3, Table 9 Date cell | Stray bracket | "24 Nov 2026]" → "24 Nov 2026" |
| 6 Dec 2026 | 2.3 | British spelling | "most favored properties" → "most favoured properties" |
| 6 Dec 2026 | 5.1 | British spelling | "buyer comments and favorites." → "buyer comments and favourites." |
| 6 Dec 2026 | 5.2 | British spelling (three words) | "for synchronization", "summaries synchronized", "18 synchronized PostgreSQL summaries" → "synchronisation", "synchronised", "synchronised" |
| 6 Dec 2026 | 5.3 | British spelling | "18 synchronized PostgreSQL summaries" → "18 synchronised PostgreSQL summaries" |
| 6 Dec 2026 | 7 | British spelling | "the synchronization of buyer" → "the synchronisation of buyer" |

Checked with the report check on the 06:00 snapshot: 0 backticks left, 38/38 figures with dated captions, 12/12 tables complete, every table cited, no American spelling left outside object names (favorites_desc_id_asc, favorites, Catalog) and reference titles. Figures 9 and 10 are still not cited in the text: that is one of the comments to Mohammed Mahmood. Still open: 13 comments (Stage C, Sun 6 09:00 and 12:00).

## Tue 22 Dec – final pass

Done by Ahmed (S2) for the whole team, by agreement. The shared document is still IT8417_Report_Draft.docx; the version before this pass is in its Version History.

| Section | What changed |
|---|---|
| Cover | Submission date is 26 December 2026 |
| Whole document | Template page, guidance boxes and checklist removed; the 23 comments worked through and closed; contents table updated; one caption and table style |
| 2.3, 5.1–5.3 | Rewritten from the code and from a new run of all seven flows on 22 Dec |
| 2 to 5, figures | Figures 4, 7–10, 13, 22 and 25–27 retaken, redrawn or cropped |
| 6.1–6.6 | Text and Figures 28–37 for the final dashboard design, captured on the cloud URL on 22 Dec |
| 7, 8 | Sync now numbers of 22 Dec; references in alphabetical order, one link style |
| Appendix B | Table B1 and Figure 38 recounted at commit `5e292fc` |

Checked on the final file: 0 comments, 38 of 38 figures with dated captions and cited in the text, 12 tables, no placeholder left. One fact is highlighted in yellow because only the team can confirm it: how the password is handed over (Appendix A).

Still open from the Definition of finished: item 12, a dated record that the exposed Databricks token was revoked and replaced.

## Wed 23 Dec – new page structure

Done by Ahmed (S2) for the whole team, by agreement, in the same shared document.

| Section | What changed |
|---|---|
| 5.2 | Flow 3 test on home 1006 (Figure 36), then Flow 4 run again |
| 6.1–6.6 | Text for the new page order, the story of home 1006, the layer view and the database status in the sidebar; Figures 28–37 retaken on the cloud URL |
| 6.1 | The Story mode switch in the sidebar; Figures 28–37 retaken once more the same evening, so that they show it |
| 7 | Sync now numbers of 23 Dec |

The row counts of the report still quote the reference run of 23 November 2026. Where a figure shows a later live number, its caption says so.

## Thu 24 Dec – final check against the brief

Done by Ahmed (S2) for the whole team, by agreement, in the same shared document. The version before this pass is in its Version History.

| Section | What changed |
|---|---|
| Table 1, Appendix A | Cluster name as Atlas shows it: RealEstateDB |
| 2.4 | Why the column is vector(384) and not vector(1536) as in Appendix H, and what the change costs |
| 3.9, 7 | Sync now usually takes two to four minutes (132 to 236 seconds from 23 Nov to 24 Dec) |
| 5.3 | The second run of all seven flows, 24 Dec 2026 |
| 6.1 | Six pages, and the shared design code in `app/ui.py` and `app/visuals.py` |
| Appendix A | The password is in `Group4_Access.txt`, submitted privately; how to sign in to each platform; Resume project for Supabase. The last yellow mark is gone |
| Appendix B | Table B1 and Figure 38 counted again at the last commit |
