# Phase 1 - minimal CE Coach (Sabin dai, 2026-12-17)

Replaces the long flow in PRD.md for the first release. PRD.md stays as the long-term picture until Sabin dai says otherwise.
Boundary in CLAUDE.md still applies: drafts come only from the client's facts, missing facts stay visible.

## What the app does (and nothing more)
1. **In:** the client's documents (transcript, CV, letters, own project files) plus one details box.
2. **Out:** 3 CE drafts (CE1, CE2, CE3 = 3 projects). Assumption, confirm with Sabin dai: "3 variants" means the 3 CEs.
3. **Preview** each CE in the app, as a document page.
4. **Download** each CE as .docx, and all three as one zip.
5. **Review required:** every section that the applicant must check is marked, with the reason
   (a [MISSING: ...] blank, thin facts, a rule error, or the standing "restate in your own words" note).
6. **Figure needed:** every place that needs a figure is marked as a slot with alt-image text
   (what the image must show, and which of the client's own files it should come from). The app never makes figures.
   A picture is put in a slot only from the client's own files: clear text evidence (2 real shared words, not words
   like chart or plot) places it; for an open slot the text evidence shortlists pictures and, in live mode, the model
   looks at them and may say none. It never guesses, and any error or offline mode leaves the slot open. No picture is
   made or edited.

## Not in Phase 1 (hidden from the flow, code archived after approval)
Gates G1-G4, project picker page, profile editor, sources page, build-progress page, cost dashboards,
Summary Statement, EA-comment loop.

## Screens
Two tabs, no sidebar, no mention of the AI vendor or its status anywhere in the UI.
- **Home** = "Make a new CE report": client code (new or existing), documents (4 upload slots), details box,
  own-work confirmation, Generate. A client is created only when drafts are generated.
  While it runs, a card lists 5 stages (read documents, find projects, choose projects, collect facts, write
  drafts) with the time so far, driven by `on_progress(label, fraction)`. After it, a result card names the CEs
  written and groups the CEs not written under one reason each. The form is cleared only when all 3 are written, so
  details can be added and Generate pressed again. Empty details never erase saved details.
- **Client reports** = search by client code, a list of clients (reports, sections to review, figure slots, created
  date), open one to preview the drafts and download them. Downloads are named by client code (PS-0011_CE1.docx).

## Contract between backend and UI (real names, all in app/core)
- `pipeline.generate_all(case_id, details="", attested_by="", on_progress=None)` documents + details -> 3 drafts.
  Fewer than 3 real projects: the missing CEs come back as skipped with a plain message, never padded.
- `draft.review_flags(case_id, ce_no) -> {section_key: [{"level": "critical|high|low", "reason": str}, ...]}` (flagged sections only). UI and Word export both use it. Client pictures in figure slots: `figures.placed` (see ARCHITECTURE.md).
  Now (backend session): each flag is `{"level": "critical|high|low", "reason": str}`, highest level first, order in `draft.LEVELS`.
  `ui/data.py` turns them back into plain reasons; `ui_next/data.py` keeps the levels (a plain reason still counts as `high`).
- Review levels in the redesigned UI (`ui_next/`): a level tag beside every reason (rose critical, orange high, gray low),
  the section tag takes the top level, the client list shows the count plus the top level. `[MISSING: ...]` blanks always
  stay visible. The "applicant must restate it in their own words" note shows once per document, never as a flag.
- A figure slot whose client image was found shows the image with the file name as caption (found by text evidence, or by the
  model looking at the shortlist, see ARCHITECTURE.md; a wrong picture is worse than none); other slots keep the dashed
  frame with alt text. `figures.placed(case_id, ce_no) -> {n: {"name", "uri"}}` gives the pictures (slow: only the open client
  page asks, `data.load(case_id, pictures=True)`); `figures.placements(case_id, ce_no)` is the cheap call the list uses.
  Open slots (no client picture) are what the list and the stat tile count.
- Markers inside draft text: `[MISSING: what]` and `[FIGURE n: alt text]`. Nothing else is added to the text or the Word file.
- Project choice (2026-12-17): the 3 CEs prefer projects tied to subjects in the last 3 semesters of the transcript (8 semesters: 6, 7, 8), after real project material and before cost; see CE-RULES.md 3a.
- Sources per CE, app view only (never in the Word file; the UI wires them through its `data.py`; details in ARCHITECTURE.md and CE-RULES.md 3b):
  - `refs.files_used(case_id, ce_no)` -> `[{name, supplied, path}]`: the client's own files used. `path` is local: offer it as a download.
  - `refs.references(case_id, ce_no)` -> `[{kind: "paper" | "standard", text, section, visit_url, pdf_url or None}]`. Paper = checked DOI link in `visit_url` (the must-have), optional open-access `pdf_url` link. Standard = from the Fact Sheet, `visit_url` is a web search (label it "Search"), `pdf_url` None. No number field, nothing is marked in the draft text. Empty list = show nothing.
- `export.export_ce(case_id, ce_no) -> Path` (.docx, yellow REVIEW REQUIRED lines, figure slots with alt text),
  `export.export_all(case_id) -> Path` (.zip).
- Clients are saved under a CODE like PS-0011, never a name: `db.create_case`, `db.find_cases`, `db.next_code`.
- Document check: `extract.cross_check(profile) -> [{"level": "warn" | "error", "message"}]`, saved with the reading failures as `profile["flags"]`
  (kv `profile`). `ui_next/data.py` `doc_checks(case_id)` reads it (errors first; `None` = documents not read yet). It shows at the top of
  New report once the documents are read, and in the client page header. A note only: it never blocks Generate and never changes a draft.
- Applicant review (2026-12-17): under each CE preview, a name box and one tick box per section ("read and restated in my own words"). When
  every section is ticked, `Download clean CE n (.docx)` appears (`export.export_ce(clean=True)`: no review summary, no REVIEW REQUIRED lines,
  the draft note and every blank stay). A new draft run clears the ticks. The plain `Download CE n (.docx)` is unchanged. Backend: `ui_next/data.py`
  `review_state`, `set_review`, `clean_docx_bytes`; details in ARCHITECTURE.md.
- Sources view: a tab on the client page (CE 1, CE 2, CE 3, Sources, Activity). It lists the client's own files (pick one to read it on the
  page: a picture, or the text of a Word, PDF (first 15 pages, as text) or text file, with Download beside it; `ui_next/data.py` `preview()`) and the references (Visit, Search and PDF
  links are the only things that open a new browser tab). Nothing about sources sits under the draft.
- Each UI talks to the backend only through its own `data.py` (`ui_next/data.py`, `ui/data.py`).

## Layout and ownership (one owner per file)
| Owner | Files |
|---|---|
| backend session | app/core/*, tests/*, docs/ARCHITECTURE.md |
| UI session | ui_next/*, ui/*, run.bat, docs/PHASE1.md |
Run: double-click `run.bat`. It starts the redesigned UI, `ui_next/` (http://localhost:8601, set in `ui_next/.streamlit/config.toml`).
`ui/` is the earlier minimal UI, kept and untouched: start it by hand with
`cd ui` then `..\.venv\Scripts\python.exe -m streamlit run app.py` (Streamlit's default port 8501).
Tests (run each on its own, both folders have a `data.py`): `.venv\Scripts\python.exe -m pytest -q` (backend),
`.venv\Scripts\python.exe -m pytest ui_next -q` (default UI) and `.venv\Scripts\python.exe -m pytest ui -q` (earlier UI).
The very first Streamlit UI is archived in `_archive/old-ui/` (not deleted).

## Design direction (unslop skill, CC BY 4.0, by Damir Sokolovsky, github.com/heydamir/unslop)
- Product: turns a client's documents into 3 reviewable Career Episode drafts for an Engineers Australia CDR.
- Character: calm, exact, plain-spoken.
- World: a proofreader's desk - paper, ink, red-pen margin marks.
- Moments: the CE preview drawn as a real document page; review flags and figure slots as margin marks.
- Signature: the margin flag (small tag in the left margin) for "Review required", and a dashed frame for a figure slot.
- Rules: neutral surfaces, one accent, no emoji, sentence case, 4px grid, no gradients or glow.
