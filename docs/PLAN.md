# Plan

Build loop for every milestone: write the test (synthetic data) -> smallest code -> run -> read real output -> fix ->
next. Stop only when the "Done when" list passes. `/loop` is not used unless Sabin dai asks.

## Goal text (paste into /goal for a milestone)
"Finish milestone <Mx> in docs/PLAN.md. Done only when every 'Done when' line passes with real command output.
Obey the hard boundary in CLAUDE.md."

## Milestones
| # | Name | Done when |
|---|---|---|
| M0 | Setup | Python env and Streamlit app start. Case can be created and listed. SQLite schema exists. `.env` holds the key and is ignored. One Gemini test call works and the token meter shows it. |
| M1 | Intake + extraction | 4 slots accept PDF/DOCX/image/TXT. Continue is blocked without transcript + CV. Synthetic transcript and CV produce a Case Profile with source refs. Cross-checks fire on a planted mismatch. G1 saves name + date. |
| M2 | Projects + facts | Candidates listed with subject mapping (the last 3 semesters of the transcript first). Fewer than 3 real candidates shows "not ready" with questions. Fact Sheet saved. Attestation + G2 required before a CE opens. |
| M3 | CE workspace + checker | All AUTO rules in CE-RULES.md pass unit tests (good and bad samples). Paragraph numbering works. Figure slots highlighted. Feedback call works on a sample paragraph. |
| M4 | Sources | OpenAlex/Crossref search returns results. Add/verify/open source works. A paper not returned by an API cannot be added. Sources tab shows "used in" per CE section. OA PDFs saved locally. |
| M5 | Export + gates | G3 and G4 block export. One docx per CE opens in Word with numbered paragraphs, highlighted slots and references. Sources list and checks report written to output/. |
| M6 | Dry run | Sabin dai runs one synthetic case end to end and gives a verdict vs the ChatGPT-prompt flow. List of fixes. |
| Phase 2 | Later | Summary Statement, EA-comment loop, other disciplines, email intake (n8n only if wanted). |

## Order of work now
1. Sabin dai reads PRD, says "ok" or changes. 2. M0. 3. One milestone per session turn, reported at the end of each.

## Optional (ask first, not done)
- Project skill `ce-writing-rules` if CLAUDE.md + CE-RULES.md prove too heavy.
- Hook or agent: none planned.
