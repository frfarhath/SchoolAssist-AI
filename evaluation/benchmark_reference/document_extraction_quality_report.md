# SchoolAssist AI — Document Extraction Quality Report

**Audit date:** 19 December 2026  
**Collection:** Royal International School Policy Documents  
**Manifest version:** 1.0  
**Manifest generated:** 2026-12-19T07:06:45.348850+00:00  
**Extraction method recorded in manifest:** PyMuPDF, `page.get_text("text", sort=True)`  
**Authority:** Original supplied PDF files; TXT files are extraction outputs.

## Executive result

- 15/15 expected PDF/TXT pairs are present.
- 96/96 original PDF pages were checked.
- 96/96 TXT page markers are present and sequential from page 1 to the final PDF page.
- All 96 TXT page blocks match an independent PyMuPDF text extraction from the corresponding original PDF after whitespace normalization.
- All 15 PDF SHA-256 hashes match the values recorded in the manifest.
- No empty-text PDF pages, replacement characters or extraction failures were detected.
- Visual contact sheets of all 96 PDF pages were inspected. The pages are text/vector based; no embedded raster page images were detected. Tables are visually laid out and their text is present in the extracted output.

## Per-document results

| Document ID | Document | PDF pages | TXT page markers | Manifest PDF hash matches | Page text matches | Empty pages | Failures |
|---|---|---|---|---|---|---|---|
| RIS-SH-2026 | Student Handbook | 10 | 10 | Yes | Yes | No | None |
| RIS-ATT-2026 | Student Attendance Policy | 7 | 7 | Yes | Yes | No | None |
| RIS-LV-2026 | Student Leave Policy | 6 | 6 | Yes | Yes | No | None |
| RIS-EX-2026 | Examination and Assessment Policy | 7 | 7 | Yes | Yes | No | None |
| RIS-AR-2026 | Academic Rules and Regulations | 6 | 6 | Yes | Yes | No | None |
| RIS-CC-2026 | Student Code of Conduct | 6 | 6 | Yes | Yes | No | None |
| RIS-DP-2026 | Disciplinary Procedures Policy | 5 | 5 | Yes | Yes | No | None |
| RIS-WS-2026 | Student Welfare and Safeguarding Policy | 7 | 7 | Yes | Yes | No | None |
| RIS-TSH-2026 | Teacher and Staff Handbook | 7 | 7 | Yes | Yes | No | None |
| RIS-ADM-2026 | Admissions and Enrollment Policy | 6 | 6 | Yes | Yes | No | None |
| RIS-FP-2026 | School Fees and Payment Policy | 5 | 5 | Yes | Yes | No | None |
| RIS-IT-2026 | IT and Acceptable Use Policy | 6 | 6 | Yes | Yes | No | None |
| RIS-TR-2026 | School Transport and Bus Safety Policy | 6 | 6 | Yes | Yes | No | None |
| RIS-HS-2026 | Health Safety and Emergency Policy | 6 | 6 | Yes | Yes | No | None |
| RIS-PCE-2026 | Parent and Community Engagement Policy | 6 | 6 | Yes | Yes | No | None |

## Detailed checks

### Page boundaries and numbering
Each TXT contains explicit page separators of the form `PAGE n`. For every document, page markers start at 1, increment sequentially, and equal the PDF page count. The TXT notes that its page numbers refer to the original PDF pages.

### Text consistency
Each page's TXT block was compared to `page.get_text("text", sort=True)` from the corresponding PDF. After whitespace normalization, all page pairs matched. This verifies that the TXT files faithfully reproduce the PDF's machine-readable text layer.

### Tables and structured content
Visual inspection confirmed the presence and layout of structured tables, including:
- Student daily timetable (RIS-SH-2026, p.4).
- Attendance tardy escalation (RIS-ATT-2026, p.4).
- Student leave categories, documentation and approvers (RIS-LV-2026, p.4).
- Assessment grading scale (RIS-EX-2026, p.3).
- High-school credit requirements (RIS-AR-2026, p.3).
- Four-tier disciplinary matrix (RIS-DP-2026, p.4).
- Staff leave entitlements (RIS-TSH-2026, p.6).
- Tuition/technology fee schedule, payment options and refund bands (RIS-FP-2026, pp.3–5).
- Assignment AI tiers (RIS-IT-2026, p.5).
- Emergency alert codes (RIS-HS-2026, p.4).
- Parent complaint resolution ladder (RIS-PCE-2026, p.6).

The extracted text preserves the table content, though column relationships can become less obvious in plain text. For retrieval indexing, preserve row/column semantics where possible or attach a normalized table representation alongside the source text.

### Repeated boilerplate
Every substantive policy page includes repeated sections titled **Implementation Standards & Operational Compliance** and **Documentation, Record-Keeping & Escalation Protocol**. They are present in the original PDFs and TXT files, so they are not extraction duplication. They appear to be generic template language repeated across documents. They have been recorded separately in the inventory and should not be mistaken for policy-specific operational detail without validation.

### Limitations and interpretation
An exact text-layer match demonstrates extraction fidelity, not that the policy itself is complete, internally consistent, current beyond the supplied academic year, or legally/operationally correct. The PDF collection is the authority for this benchmark. No external policies or real student records were used.

## Stage 1 conclusion

**Extraction status: PASS for text extraction and page alignment.**  
No re-extraction is indicated by the checks performed. Retain the original PDFs and use document ID + original PDF page + section heading as the benchmark evidence locator.
