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
| S1 Ammar | Appendix C AI-use statement still a placeholder; team OK needed | App. C | Wed 2 Dec (OK Thu 3 20:00) |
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
