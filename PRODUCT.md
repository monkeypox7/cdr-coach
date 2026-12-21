# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Existing codebase: Python 3.13, Streamlit, SQLite, python-docx. Runs locally at http://localhost:8501. The app logic lives in `app/core/` and is independent of Streamlit.

## Users

An internal preparation team (Sabin dai, project managers, team leads, writers). They prepare Engineers Australia Career Episodes for many clients, one client at a time, all day. They work at a desktop. They read English; the team talks in Nepali and English. They are time pressed and want few clicks.

## Product Purpose

Take a client's documents (transcripts, CV, letters, own project files), read them automatically, and produce three Career Episode drafts in the team's house format as Word files, with the sources used and a check report kept per client. Success: one client goes from upload to three downloadable drafts in a few small steps, with fewer misses than the manual ChatGPT-prompt flow.

## Positioning

The only tool in the team's workflow that ties every sentence of a Career Episode to a fact the client supplied and every reference to a real, linked source, and checks the team's template rules automatically.

## Operating Context

- Inputs: transcripts (diploma, bachelor, master), resume, reference and experience letters, the client's own project files, free notes.
- Output: three .docx Career Episodes (numbered paragraphs, highlighted figure slots, references), a sources list, a checks report.
- Template rules: docs/CE-RULES.md. Flow: docs/FLOW.md. Contracts: docs/ARCHITECTURE.md.
- The team's TL reviews are optional ticks that never block drafting or download.
- The AI service is an internal detail. The main UI never names the vendor, models or token counts. Those live on a Settings page.

## Capabilities and Constraints

- Every Career Episode is built from a project the client really did. Facts come from the client's documents and answers. Missing facts become questions or visible blanks, never invented content.
- No outside or Google projects presented as the client's work. No reuse of other clients' text. No faked figures: figure slots point to the client's own files.
- Each client needs an own-work confirmation per Career Episode before drafting.
- Free stack except the AI API. Local only. Test project, not commercial.
- Undecided: other engineering disciplines beyond Mechanical; Summary Statement.

## Brand Commitments

Name: CE Coach. Copy rules from the user: no emojis, no decorative dashes or hyphen styling, no AI-sounding copy, plain words.

Standing commitment (Sabin dai, 2026-12-17, for the redesign in `ui_next/`): a modern SaaS workspace at the craft level of Notion and Attio, with a left sidebar. Not a boxed grid of cards, not a drawing sheet. Colourful but calm: pastel tags and icon chips, one iris accent for the main action. Real icons only (Lucide, inline SVG); never emojis or dots as status. Fonts: Schibsted Grotesk (headings, numbers), Albert Sans (interface), Literata (draft text). Review flags carry a level (critical, high, low) and the most serious comes first. Colour roles: iris = main action, green = done, rose = critical, orange = stopped or high, amber = blank to fill, sky = figure, gray = low or optional.

## Evidence on Hand

Reference documents in `requirements and details/` (CDR notes, Career Episode template, Mech prompt template, two flowcharts). Synthetic demo client in `tests/fixtures/`. No real client data may appear in the UI, tests or logs.

## Product Principles

1. Small steps. One decision or one input per screen; the next action is always obvious.
2. Automatic first, manual only for what the machine cannot know. The system reads, extracts, finds, drafts; the person confirms and answers.
3. Show the evidence. Every extracted value shows its source; every draft claim traces to a client fact; every reference opens.
4. Quiet internals. Technology and vendor details stay out of the working screens.
5. Per client, everything in one place: steps, sources, report, files.

## Accessibility & Inclusion

Desktop first, keyboard usable, visible focus, text contrast at least 4.5:1. Plain English with short sentences for a team that reads English as a second language.
