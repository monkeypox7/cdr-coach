# PRD - CE Coach (v1.0, locked for build 2026-12-17)

Status: locked for build. Changes only by Sabin dai's decision.

## 1. Problem
Preparing 3 Career Episodes per client is slow and easy to get wrong today:
- Documents are checked by eye (transcript, CV, letters). Details get missed.
- Project choice is not tied to transcript subjects in a repeatable way.
- CE template rules (sections, word counts, tense, person) are checked by hand.
- Sources (papers, standards, files) are scattered; nobody can say later what was used.
- Content comes from copy-pasting prompts into ChatGPT, with no record and no checks.

## 2. Goal
One local app that takes a client's documents, finds what is missing, helps the client's REAL projects become 3
well-formed Career Episodes, checks every template rule automatically, keeps a source trail, and exports Word files.
Better than today means: fewer misses, faster checks, a traceable source list, same format every time.

## 3. Users
Sabin dai (tester) on one Windows PC. Roles (PM/TL/designer) are only names on review checkboxes. No login.

## 4. Scope (MVP)
1. **Case** = one client. All files live in `data/cases/<case-id>/`.
2. **Intake: 4 separate upload slots** plus a notes box.
   - Transcripts (required, 1 or more: diploma, bachelor, master).
   - Resume/CV (required, 1).
   - Reference / experience letters (optional, many).
   - Own project files and own earlier drafts (optional, many).
   - Notes textbox for anything extra. Accept PDF, DOCX, JPG/PNG, TXT. Block "continue" until transcript + CV exist.
3. **Extraction** into an editable Case Profile, each field linked to its source file/page.
   - Transcript: university, level, faculty/program, start/end year, total semesters, credit hours, subjects per semester.
   - CV: education, employers, titles, dates, duties, projects, software/skills.
   - Letters: type, employer, dates, duties found. Checklist from EA (see CE-RULES.md section 4).
   - Cross-checks: CV vs transcript (university, years), date overlaps, missing items.
4. **Gate G1** (TL): transcript + CV verified. Name + date.
5. **Project candidates** from the client's real material only (own files, academic projects, work duties).
   - Each candidate shows subject mapping (the last 3 semesters of the transcript first, e.g. 6, 7, 8 of 8), evidence, and gaps.
   - If fewer than 3 real candidates exist, the app says "not ready" and lists what to ask the client. It never fills the gap.
6. **Gap questionnaire** -> client answers -> **Fact Sheet** per CE (role, solo/team, organisation, duration, location,
   tools, parameters, steps, results, problems, solutions, team tasks, standards).
7. **Own-work attestation** per CE (who confirmed, date). **Gate G2** (TL): own projects + documents verified.
8. **CE workspace**, one page per CE, section by section (template in CE-RULES.md).
   - Facts panel, starter outline built from the Fact Sheet (sentence starters like the Mech template), the client's own text.
   - Live checks: words, person, tense, minimum counts, numbered paragraphs.
   - AI feedback on the client's own text (clarity, missing facts, tense). AI does not write the final text.
   - Figure slots: highlighted "[FIGURE n: what it should show - client's own file]". The app never makes figures.
9. **Sources**: per case and a global library, viewable any time.
   - Fields: type, title, authors, year, DOI/URL, local file, found via, date retrieved, used in (CE section), human-verified.
   - Papers come only from OpenAlex/Crossref results (never invented by the model). Open-access PDFs are saved locally.
   - Standards (IS/ISO/BS) are typed in by a person and marked unverified until checked.
10. **Gates G3** (TL): work-based project matches the reference letter. **G4** (TL): final CE QA. Export is blocked until
    G1-G4 are done (can be forced with a written reason).
11. **Export** to `data/cases/<case-id>/output/`: one `.docx` per CE (house format, highlighted figure slots, references),
    `sources.xlsx`-style list (CSV or docx), case profile + checks report.
12. **Cost meter**: tokens and estimated cost per step, so the paid part stays visible.

## 5. Out of scope
- Outside/Google projects as client work, reuse of other clients' text, plagiarism evasion, design/figure creation.
- Summary Statement, CPD statement, EA-comment loop: phase 2 (they must use the client's real work too).
- Accounts, multi-user, hosting, payments, n8n or other workflow tools (add later only for triggers like email intake).

## 6. Content generation (how)
Google Gemini API (AI Studio key), split by job and routed by complexity (cheap / mid / strong tier, set in `.env`).
Every call gets only what that step needs. Thinking tokens are off for cheap steps to save cost.
| Step | Tier | Input | Output |
|---|---|---|---|
| Extract | cheap (mid if input is big) | document text or PDF/page images | JSON profile with source page refs |
| Questions | mid | profile + rules + missing fields | questions for the client |
| Outline | mid | Fact Sheet + section rule | starter outline, blanks where facts are missing |
| Feedback | mid | the client's text + rules | short, specific suggestions |
| Source ranking | cheap | API results from OpenAlex/Crossref | which results fit the section |
| Final review | strong (once per CE, optional) | whole CE + rules | list of issues |
Rules: no fact without a Fact Sheet or source line; missing fact -> highlighted blank or a question; PDFs: free text
layer first, then send the PDF/page image to Gemini when scanned. Token meter always visible. Use FAKE client data in tests:
the free AI Studio tier may use submitted content to improve Google products.

## 7. Free stack
Python, Streamlit, SQLite, pypdf, python-docx, httpx. OpenAlex, Crossref (free APIs). Local disk only.
Paid: Gemini API only.

## 8. Privacy
Client files are personal data. Local disk only, `data/` never committed, never logged. Files go to the Gemini API only for
steps that need them, and the UI shows which steps send what.

## 9. Success (test project)
- Synthetic case runs end to end: intake -> profile -> 3 CE -> export, with real command output proving each step.
- Rule checker catches every rule in CE-RULES.md that is marked "auto" (unit tests).
- Sources tab lists every paper/standard/file used in each CE.
- Sabin dai says it is faster and safer than the ChatGPT-prompt flow on one dry run.

## 10. Assumptions (change if wrong)
- Discipline starts with Mechanical (Mech template); others added as templates later.
- House rules follow `Career Episode Guidelines.docx` by default (CE 2,000-2,500 words, PEA 750+ in 5+ paragraphs; docs/CE-RULES.md 2b). The Mech template numbers (six counted sections about 700) stay as an optional profile, `CE_RULES=mech` in .env (docs/CE-RULES.md 0 and 2a). EA's own CE word limit is not in the Jan 2026 guide, so it is not enforced.
- The 16 competency elements list is loaded from EA's own template file when supplied. Not typed from memory.
