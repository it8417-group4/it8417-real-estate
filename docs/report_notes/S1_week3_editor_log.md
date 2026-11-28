# S1 Week 3 editor log (Ammar)

Report editor: Ammar (S1). Shared document: IT8417_Report_Draft.docx (Word for the web).

## Consistency pass, Sat 28 Nov 2026 22:25–23:10 (Bahrain, UTC+3)

Snapshots: before 22:25 (sat_before), after 23:08 (sat_after), kept outside the repository. The after copy holds 32 comments, and a block-by-block comparison with the before copy shows no wording change in anyone else's section.

### What was checked

- Headings and their order against the template: 34 of 34 match.
- Words per section against the targets (±10%).
- Placeholders left in the text.
- Figures 1–38: image in place, caption directly under it, order, "(captured DD Mon 2026)" suffix, cited in the text.
- Tables 1–10, A1 and B1: caption above, no "[ ]" cell, cited in the text.
- Named objects against the Fact Pack (FP-2, FP-5) and git ls-files.
- Numbers against the reference run (sama_sync_now, run 1053638527435998, 23 Nov 2026): Table 2 against bronze, Table 3 against staging, fact_viewing against stg_viewing, one run ID and date everywhere.
- Cross-references, British spelling and style in prose.
- Section 8: one pattern, alphabetical order, citations matched both ways.
- Each section read against the marking points in its guidance box.

### Editor fixes (formatting, numbering, captions, typos)

| Type | Count | Where |
|---|---|---|
| Caption format and date suffix | 4 | Figure 25 (Caption style, suffix "(captured 25 Nov 2026)"); Figure 26 (image moved out of the caption paragraph, suffix "(captured 18 Nov 2026)"); Figure 27 (suffix "(captured 18 Nov 2026)") |
| Layout | 1 | Empty paragraphs between the Figure 25 image and its caption removed |
| British spelling | 1 | 5.1 ("synchronises") |
| Stray formatting | 1 | 5.1 body text set back from bold to regular |
| Screenshot checklist | 38 rows | 25 ticked, 13 marked "Missing – owner – reason" |

In my own sections: the front-matter reference-run date was corrected to Mon 23 Nov (FP-4). The section 1 seed sentence now says the eight tables were expanded to 159 rows on 17 Nov, matching 2.1 and FP-9. The section 7 conclusion was placed under 7, above the owners' bullets (117 words).

Left for the export pass: stray monospace fonts in 3.1–3.5 body text (a clear-format would also remove the bold run-in labels, so they need a by-hand fix); the editor note in the Bahrain Polytechnic reference entry (section 8, P19).

### Content comments to owners (Word comments, due Sun 29 Nov 13:00)

The Sat 20:00 fix deadline had already passed when the pass ran, so all comments are due Sun 29 13:00, before the draft export.

| Owner | Comments | Sections |
|---|---|---|
| Sama (S3) | 8 | 2.2 (length; Figures 4–6 not cited or inserted), 3.6 (gold check result), 3.7 (Table 6 empty with [date]/[ID]; Table 6 notes dated 18 Nov and map rows), 6.4 (Figures 32–34 not inserted; test date and viewing 4031 vs 4032), 7 (bullet has two sentences) |
| Ahmed (S2) | 7 | 3.3 (Table 3 step names; Cleansing row tables; length 324 vs ~250), 3.5 (listing role), 4 (what is lost), 6.3 (length 81 vs ~70), 7 (bullet missing) |
| Mohammed Mahmood (S4) | 14 | 2.3 (empty), 5 (length 134 vs 600–750), 5.1 (inspection reports; flow 6 direction; how IDs stay consistent; dashed arrows), 5.2 (Tables 8–9 not cited; flow 3 evidence figures; flow paragraphs missing), 5.3 (Table 9 caption scope; Table 9 cells empty and flow 4 expected; summary missing), 6.5 (empty), 7 (bullet missing) |
| Mohammed Sami (S5) | 3 | 6.6 (pgvector not named as the live source), Appendix B (commit counts of 24 Nov), Appendix A/B (Tables A1, B1 and Figure 38 not cited) |
| Total | 32 | |

### Missing items

| Item | Owner | Reason |
|---|---|---|
| Section 2.3 text | Mohammed Mahmood (S4) | not received by Sat 28 |
| Section 5.2 flow paragraphs and 5.3 summary | Mohammed Mahmood (S4) | not received by Sat 28 |
| Section 6.5 text | Mohammed Mahmood (S4) | not received by Sat 28 |
| Section 7 limitation bullets | Ahmed (S2), Mohammed Mahmood (S4) | not received by Sat 28 |
| Figures 4, 5, 6, 22 | Sama (S3) | not received by Sat 28 |
| Figures 32, 33, 34 | Sama (S3) | PNG files on main, not inserted by Sat 28 |
| Figures 7, 8, 9, 10, 35, 36 | Mohammed Mahmood (S4) | not received by Sat 28 |
| Table 6 rows and caption | Sama (S3) | not filled by Sat 28 |
| Table 9 Result, Date, Tester | Mohammed Mahmood (S4) | not filled by Sat 28 |

### Status of tables and figures (Sat 28 23:08)

- Tables 1, 2, 3, 4, 5, 7, 8, 10, A1, B1: filled, caption above. Tables 8, 9, A1 and B1 are not cited in the text (comments sent).
- Table 6: one cell of 19 filled, caption has [date] and [ID] (comment sent).
- Table 9: 21 "[ ]" cells (comment sent).
- Figures in place: 25 of 38 (1–3, 11–21, 23–31, 37, 38). Missing: 4–10, 22, 32–36 (13), listed above with owner and reason.
- Reference run: one run ID (1053638527435998) and one date (23 Nov 2026) in the text after the front-matter fix. Table 2 total 159 equals the bronze total in docs/sync_now.md; Table 3 staging outputs (30, 26, 57) equal the reference run.
- Section 8: 9 entries, alphabetical, one APA 7th pattern; the Bahrain Polytechnic entry is not cited in the text yet.
