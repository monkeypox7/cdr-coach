# CE Rules (checkable)

Sources: HOUSE = `requirements and details/Career Episode Guidelines.docx` (the SOP, default), `Career Episode Template (1).docx`
and `Mech Template (1) - Copy.docx`.
EA = Engineers Australia, "Prepare your Migration Skills Assessment application", Jan 2026.
Check type: AUTO = code checks it. LLM = model flags it, human decides. MANUAL = human checks.

## 0. Rule profiles (`CE_RULES` in .env, `templates.use`)
One rule set is active at a time; sections 1 to 3 below say which numbers belong to which.
- `guidelines` (default): `Career Episode Guidelines.docx`. Numbers and behaviour in 2b.
- `mech`: `Mech Template (1) - Copy.docx`. Numbers in 2a. Every section after Problems may stay empty (`OPTIONAL`), a solo
  project gets one fixed Team Management sentence, Duties start with "To".
Both keep the Hard boundary: nothing is invented. Where the Guidelines ask for more than the facts give, the draft shows a
visible `[MISSING: ...]` question, never padding.

## 1. Whole CE
| ID | Rule | Source | Check |
|---|---|---|---|
| G1 | 3 CEs per client | EA | AUTO (count) |
| G2 | Each paragraph numbered | EA | AUTO |
| G3 | Guidelines: all sections except the Organizational Chart add up to 2,000-2,500 words (`templates.TOTAL`), warn outside. Mech: the six sections that carry a word count (Nature of Work, PEA, Problems, Creative Works, Team Management, Codes) add up to about 700; warn outside 600-800 (`rules.COUNTED`, `WORDS_MIN`, `WORDS_MAX`). Other disciplines, Phase 2, not active: total 2000-2500. | HOUSE (Mech template) | AUTO |
| G4 | First person singular, own role clear | EA, HOUSE | LLM |
| G5 | Same format for academic and work CEs | HOUSE | AUTO (section list) |
| G6 | No software version numbers in design/analysis text | HOUSE | AUTO (regex) |
| G7 | No dates in figure notes of design/simulation | HOUSE | AUTO (regex on captions) |
| G8 | All 16 competency elements shown at least once across the 3 CEs | EA | MANUAL until element list file is supplied (unverified list) |
| G9 | Work-based CE needs an employer reference letter | EA | AUTO (letter present) |

## 2. Sections in order
Introduction, Background, Objectives, Nature of Work, Organizational Chart, Duties, PEA, Technical Problems and
Solutions, Creative Works, Team Management, Codes and Ethics, Summary. (HOUSE)

| Section | Rule | Check |
|---|---|---|
| Introduction | Title, location, duration. Source type (bachelor / master / work) decides university or organisation name, taken from CV. Solo or team stated. | AUTO fields + MANUAL |
| Background | 2 paragraphs. P1: topic basics, present tense, at least 5 lines. P2: works done in order, past tense, passive. | AUTO (count, tense hint) + LLM |
| Objectives | 1 main objective + at least 2 specific objectives that read as benefits. | AUTO (count) |
| Nature of Work | First person, past tense. About 100 words (Mech template). | AUTO words + LLM |
| Organizational Chart | Matches solo/team and the client's position. | MANUAL |
| Duties | One line per PEA part. Mech template: 6-7 points, each starting with "To". | AUTO |
| PEA | First person, past tense. Mech template: above 150 words in total (minimum 150, error `PEA-MINW`; no paragraph rule). Other disciplines, Phase 2, not active: at least 5 paragraphs, each at least 150 words, total at least 750; 8-10 paragraphs when the source is rich. | AUTO |
| PEA parts | Literature review; Parameter/Resource selection; Design/Calculation/Experimental setup; Simulation/Testing; Results and Conclusion. | AUTO (headings) + LLM |
| Tech Problems | Mech template: 2 problems, each in its own paragraph, about 150 words in total (warn outside 120-180, about 75 each; unverified reading, see 2a). First person past. Order: Problem, Influence, Cause, Research, Implementation, Results. Other disciplines, Phase 2, not active: each paragraph at least 130 words. | AUTO count/words + LLM order |
| Creative Works | At least 3 lines (about 100 words in Mech template). Built from a solution, without mentioning the problem. | AUTO + LLM |
| Team Management | About 100 words. Tasks, assigning, methodology, supervising, meetings, coordination, reports. | AUTO + LLM |
| Codes and Ethics | At least 2 codes/standards (IS, ISO, BS...). About 100 words. | AUTO count + sources link |
| Summary | 2 paragraphs. P1: third person, past tense, at least 5 lines, conclusions. P2: first person, past tense, personal growth (Mech template: 2 sentences). | AUTO + LLM |

## 2a. Mech template word counts (`CE_RULES=mech`)
Quoted from `Mech Template (1) - Copy.docx`: Nature of Work "about 100 words"; PEA "Word count above 150 words";
Problems and Solutions "Word count around 150 words", "2 problems and solutions in separate paragraph"; Creative Works
"About 100 words" (minimum 3 lines); Team Management "About 100 words"; Codes and Standards "about 100 words". Duties 6-7
points; Summary paragraph 2 two sentences. These six counts add up to 700, the source of the "about 700" CE size.

Numbers in the code (`templates.SECTION_RULES`, `rules.WORDS_MIN/MAX`): about 100 = warn outside 80-130 (Nature of Work,
Creative Works, Team Management, Codes); PEA minimum 150; Problems about 150 = warn outside 120-180, at least 2
paragraphs; G3 total of the six sections 600-800. Background, Objectives, Duties and Summary keep their old rules.

Unverified readings (the template does not say; chosen so the six sections stay near 700):
- Problems "around 150 words" is the total for both problems (about 75 each), not 150 per problem (that would give 850).
- PEA "above 150" is a minimum with no template maximum; the soft target in the draft prompt is 150 to 200 words, and G3
  warns when the total passes 800.
- Background, Objectives, Duties and Summary are outside the 700 (the template gives them no word count).
- Figure slots and [MISSING] blanks are not counted as words (`rules.prose_words`), so a blank never fills a count.
Thin facts give a short section and a G3 warning, never padding (CLAUDE.md boundary).

## 2b. Guidelines profile (default, `Career Episode Guidelines.docx`)
Per-section numbers (warn unless noted; "indicative, not rigid" in the Guidelines): Introduction 80-120 words; Background 2
paragraphs (exactly), 180-230 words, P1 third person at least 5 lines, P2 third person, past, passive; Objectives 1 primary +
at least 2 specific (3 lines), 50-80; Nature of Work first person past, 100-150; Duties 5-10 one-line points in PEA order,
80-120 words, each starts with "To" OR a past-tense verb (one style, error otherwise); PEA first person past, at least 750
words (error) in at least 5 paragraphs (error); Problems at least 2 paragraphs, 260-350 words in total (about 130 each);
Creative Works at least 3 lines, 40-70; Team Management 100-150; Codes and Ethics at least 2 standards, 50-80; Summary 2
paragraphs (exactly), 120-180, P1 third past at least 5 lines, P2 first past. Total 2,000-2,500 (G3).
Behaviour that differs from Mech (`draft._ask_minimums`, `draft._PROFILE_SYSTEM`):
- Problems, Creative Works, Team Management and Codes are required. With no facts the draft shows a blank, not an empty
  section: `[MISSING: technical problem 1 / 2 with its cause and fix]`, `[MISSING: your own creative or original idea ...]`,
  `[MISSING: how you planned your tasks and reported progress]` (solo) or `[MISSING: how tasks were shared in the team]`,
  `[MISSING: the codes or standards you followed]`, `[MISSING: 1 more code or standard you followed]`. The second problem, the
  second standard, the solo-planning question and the personal-learning question can be omitted in the Missing information
  panel (`completion.OPTIONAL_LEGACY`) when the client truly has none. A final clean file still needs every blank answered or
  omitted.
- Solo Team Management is written from the client's planning, supervision and documents facts, never team leadership.
- Introduction states the client's own position (Fact Sheet `role`). Summary P2 comes only from the Fact Sheet `learning`.
- Organizational Chart lists only the people in the Fact Sheet `people` field (own position marked), then the figure slot
  that points to the client's own file.
- Cross-section consistency (`rules._consistency`, low flags): every duty is explained in the PEA and in the same order;
  Creative Works shares words with the solutions or PEA; the Summary states no number the PEA and Problems lack.
- Background P1 is written only from the Fact Sheet background, scope, inputs, materials and verified sources; a general
  textbook explanation is not added (Hard boundary). Too little gives a short P1 plus a blank.
Not covered yet (left to the model reader or the applicant): Bachelor vs Master choice in the Introduction is the model's pick
from the profile hints, the six-step order inside each Problem is a prompt rule not a code check, PEA parts A-E are a keyword
check, and dates or versions printed inside a client's own screenshots are not read (only caption text is).

## 3. Evidence rules (this app, not in the templates)
- Every CE has a Fact Sheet and an own-work attestation before the workspace opens.
- Every paper or standard named in a CE is in the Sources tab. Papers come from API results only.
- Figure slots point to the client's own files. Nothing is generated. A client picture is placed when its own text
  evidence shares at least 2 distinctive words with the slot (kind-of-picture words like chart or plot and the Source file
  name do not count). A slot left open is shortlisted by text and, in live mode, the model looks at the shortlisted
  pictures; it may answer none and never guesses. Any doubt, error or offline mode leaves the slot open. No picture is made, redrawn or edited.

## 3a. Choosing the 3 projects (client requirement: last semesters first)
Order, best first (`projects.rank_key`): (1) real project material before a bare transcript subject; (2) a project tied
to a subject in the LAST 3 SEMESTERS of its transcript before the rest; (3) easier design work first (kind, scope,
solo); (4) the higher semester. The last 3 are the three highest semesters of that transcript: the education
`total_semesters` when known (or the highest semester listed, if higher), else the highest semesters listed. So 8
semesters give 6, 7, 8; 6 give 4, 5, 6; 10 give 8, 9, 10. Each transcript of a client has its own last 3. A project
with no mapped subject is not in the last 3. A total whose last semesters are missing from the file gives none (those
semesters are not on file). Subjects in the last 3 carry `last3: true` (`projects.education_subjects`).

## 3b. Sources shown in the app (not in the draft text, not in the Word file)
Per CE the app shows two lists (`refs.files_used`, `refs.references`). Nothing from them is written into the draft
or the .docx, and no model is called.
- Client's own files used: the files the project evidence points to, the CV when it has an entry for the project, the
  transcript for a project made from a transcript subject. Each shows what it supplied and can be downloaded (local).
- Papers: only OpenAlex or Crossref results (`sources.search_papers`), never invented. A paper is kept only when ALL
  hold (`refs.reliable`, `refs.choose`, `refs.doi_answers`):
  1. title, authors, year and a DOI are present;
  2. type is a journal article, a proceedings paper or a book chapter (OpenAlex `article` or `review` in a journal or
     conference, or `book-chapter`; Crossref `journal-article`, `proceedings-article`, `book-chapter`). Preprints,
     repository copies, datasets, reports and web pages are out; a retracted work is out (OpenAlex flag; Crossref
     results carry no retraction flag, unverified);
  3. no duplicate (same DOI or same title);
  4. clear evidence in the CE text: the paper's title or abstract shares clear distinctive words with the text of
     Background paragraph 1 (topic basics) or of PEA (literature review is its first part): at least 2 words from
     the title and at least 3 in all. Distinctive = 4+ letters, not a common or generic word, plural s ignored. The
     section with most shared words is shown (a tie goes to Background). No clear match: the paper is dropped;
     unmatched search results are never listed as further reading;
  5. its DOI link answers: one HEAD request to doi.org, 5 s timeout, no redirect followed; a redirect or a page (status
     below 400) passes. Publisher pages are not fetched (many refuse programs). Any error: the paper is dropped.
  The most cited papers are tried first. At most 3 papers per CE (`refs.MAX_PAPERS`) and at most 6 DOI checks
  (`refs.MAX_CHECKS`); one search of 12 results, by the Fact Sheet project title. A project made only from a transcript
  subject searches nothing.
- Visit link: the DOI link (checked). Download link: only an optional `pdf_url`, the https open-access PDF link the API
  result already carried. The app never fetches or saves a reference PDF and never uses a paywall bypass.
- Standards (IS, ISO, BS, IEC, ASTM...): only those the Fact Sheet names. The link is a web SEARCH for the text the
  Fact Sheet holds, never a guessed document link; the UI must label it a search. None named: none shown.
- Network failure, timeout, no match or mock mode (no key): no papers, the draft is written exactly as before, and
  mock mode makes no network call.

## 3c. Engineering reasoning in the draft (this app, `app/core/reasoning.py`)
An EA reader and the interview ask WHY: why this value, how the cause led to the fix, why the idea is better, what the
standard decided. The draft explains it like a careful engineer (decision, reason, effect) but only from the client's own
facts. Never from textbook knowledge presented as the client's thinking.
- Where: PEA (why a parameter, method or step), Technical Problems (cause -> fix -> effect), Creative Works (why the idea
  works better), Codes (which requirement applied, what it decided).
- A link is `stated` (the client wrote the reason) or `derived` (it only joins two facts the client gave, such as a fix that
  removes the stated cause). It is kept only when ALL hold (`reasoning.clean`): section and kind are known; every quote is
  in the Fact Sheet values or the answered questions (case and punctuation ignored, at least 5 characters); a derived link
  has two different quotes; its sentence states no number and no standard code that its own quotes lack (no arithmetic,
  no new number); no duplicate; at most 3 per section.
- No reason in the facts: a gap, shown in the draft as `[MISSING: why ...]` (one per section, no number the facts lack).
  It is a normal `high` review flag. The model never guesses the reason.
- No ask where the facts already answer (`reasoning._answered`, also for a model ask): PEA when every parameter carries a
  reason word (because, so that, to avoid ...), Creative Works when the idea does, Codes when every standard has 3+ words
  or a reason beside its code, or a step, result or answer names the code. Give the reason in those places and the
  blank and its flag are gone.
- Offline (no key): no links, only the asks. Verified papers stay as before (cited only as author and year when verified);
  reasoning stands on the Fact Sheet alone.
- Not seen (unverified limit): a spelled-out number ("twice"), and a reason hidden in the wording of a quote.

## 4. Intake checks for reference / experience letters (EA, Jan 2026)
Company letterhead; employment type (part/full time); pay rate; start and end date; job title; signed endorsement by
manager/HR/supervisor with work email and phone; company stamp if applicable; issue date; at least 5 main engineering
duties. If duties are fewer, EA accepts a job offer letter or a performance review with 5 detailed duties.
Check type: AUTO extraction + MANUAL confirm.

## 5. Open (unverified)
- EA's own CE word range: not in the Jan 2026 guide. Not enforced.
- The 16-element list per occupation category: supply EA's Summary Statement template to load it.
