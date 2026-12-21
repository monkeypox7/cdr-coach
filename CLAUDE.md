# CE Coach (cdr-report)

Local test tool that helps prepare the 3 Career Episodes (CE) of an Engineers Australia (EA) CDR from a client's REAL
work. Non-commercial test project, built by Sabin dai. Free stack; the only paid part is the Gemini API.

Read first: `docs/PRD.md` (what), `docs/CE-RULES.md` (checkable rules), `docs/FLOW.md` (flow), `docs/PLAN.md` (milestones).
Reference only (never edit): `requirements and details/` (CDR.docx, Career Episode Template, Mech Template, 2 flowcharts).

## Hard boundary (do not cross, even if asked in a later session)
EA treats CE/SS text that is not the applicant's own work, or written by a third party, as plagiarism (12/24/36 month ban,
report to Home Affairs). So this app must NOT:
- source "outside projects" (Google etc.) and present them as the client's own work;
- reuse or reword text from other clients' CEs or drafts;
- help text slip past plagiarism checks;
- create or fake design/simulation figures. Figure slots only point to the client's own files.
- invent content. Drafts (updated 2026-12-17 at Sabin dai's request) are written ONLY from the client's Fact Sheet and
  verified sources. A missing fact stays a visible [MISSING: ...] blank or a question; thin facts give a short section,
  never padding. Every draft carries the note that the applicant must read it and restate it in their own words (EA
  treats text written by a third party as plagiarism).
Every CE needs a Fact Sheet from the client plus an own-work attestation. No facts -> no CE. If a request needs a
boundary crossed, stop and tell Sabin dai.

## Stack (all free except Gemini API)
Python 3.13 venv (`.venv`) + Streamlit + SQLite, pypdf, python-docx, httpx for OpenAlex/Crossref. Local only, no accounts.
LLM = Google Gemini (`google-genai`, key from AI Studio in `.env`). `app/core/llm.py` routes each step to a cheap / mid /
strong model by complexity. Model names live in `.env`, never in code. Offline mock mode when there is no key.
Phase 1 (current scope, minimal app): `docs/PHASE1.md`. UI lives in `ui/` (3 files, talks to the backend only through
`ui/data.py`); start it with `run.bat` (http://localhost:8501). Backend contract: `docs/ARCHITECTURE.md` + PHASE1.md.
Old UI is archived in `_archive/old-ui/` (not deleted). Clients are saved under a code like PS-0011, never a name.

## Working rules
- Reply style and ASCII-only: follow the global `~/.claude/CLAUDE.md`.
- Code: load `ponytail:ponytail`. Smallest change. Rule checker = pure functions, test first.
- Tests use SYNTHETIC fixtures only (fake client). Never put real client documents in tests, logs, commits or chat.
- `data/` (client files) and `.env` (API key) are never committed or printed.
- Verify with real command output before saying done. One milestone at a time (see `docs/PLAN.md`).
- Ask before adding any hook or agent. New skill only if a real gap appears (draft first, ask before saving).
- EA facts: only what is verified (Jan 2026 EA guide). Unverified items stay marked "unverified" in the docs.

## CE Coach V2.1 Codex handoff
Read `docs/CODEX_HANDOFF_CE_V2_1.md` before changing targeted completion, evidence recovery, applicant protection or final export.
