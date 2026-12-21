# Sample clients (3 synthetic test clients for CE Coach)

Everything here is INVENTED: people, universities, companies, towns, numbers, letters, stamps. Nothing comes from a real client.
Every page carries a "synthetic test document" mark where the format allows it. Use these only to test the app. Never submit a draft
made from them to Engineers Australia, and never mix these files with the real client files in `data/`.

Each client folder mirrors the app's 4 upload slots, plus a text for the details box and an answer key.

## The 3 clients at a glance
| | A - Alpha | B - Bravo | C - Charlie |
|---|---|---|---|
| Folder | `A_fresh-graduate_academic-only_SAMPLE-A` | `B_experienced-engineer_work-based_SAMPLE-B` | `C_mixed-bachelor-master-work_SAMPLE-C` |
| Type | Fresh graduate, university projects only | Experienced engineer, work projects only | Mixed: bachelor + master's + current job |
| Transcripts | 1 (bachelor, 8 semesters) | 1 (bachelor, 8 semesters) | 2 (bachelor 8 semesters, master 4 semesters) |
| Last 3 semesters | 6, 7, 8 | 6, 7, 8 | bachelor 6, 7, 8 and master 2, 3, 4 |
| Employers / letters | none / none | 2 / 2 (one DOCX, one PDF) | 2 / 2 (one DOCX, one PDF saying "still employed") |
| Project 1 | Tensile test + FEA, lab research, small, team of 3 | Compressed air receiver design (ASME VIII), medium, design lead of a team | Master's thesis: CFD + rig, twisted-tape heat exchanger, large, solo |
| Project 2 | Solar water heating design, medium, solo | Bucket elevator shaft failure analysis + redesign, medium, solo | Waste heat recovery unit for a diesel generator, bachelor final year, team of 3 |
| Project 3 | Rice-husk briquette press (final year), build, large, team of 4 | Chilled water HVAC for a 6-storey office, large, team lead of 4 | Energy audit of a textile mill steam system, current job, team of 4 |
| Report formats | DOCX, DOCX + PDF sheet, PDF | DOCX, PDF, DOCX | PDF (thesis), DOCX, PDF |

Every project has: a report with tables and figures, 3 to 6 PNG figures (named after their subject, also embedded in the report with
alt text and a caption), and one supporting file (data log, drawing list, equipment schedule or calculation summary).
Every report holds the facts the Fact Sheet asks for: role, team size, tools, parameters with reasons, steps, numeric results, 2 technical
problems with cause and fix, an own improvement, team tasks, standards, background, objectives, scope, constraints, options, testing,
supervision and what was learned.

## Folder map (same in every client folder)
```
ABOUT.md           answer key: expected projects, every key number, what a correct run should show
details_box.txt    text to paste into the "details" box
transcript/        PDF transcript(s) with a text layer
resume/            CV (DOCX)
letter/            employer reference letters (A has none: no employer)
project/P1_.../    report + figures + supporting file, one subfolder per project
```

## How to test in the app
1. New report, client code such as `SM-0001` (letters, a dash, numbers: the app saves the code, never a name, and refuses `SAMPLE-A`).
2. Upload the files of each subfolder into the matching slot (you can select many files at once). Paste `details_box.txt` into the details box.
3. Tick the own-work confirmation (test only), Generate.
4. Compare the result with that client's `ABOUT.md`: the 3 projects chosen, the key numbers, nothing invented, missing facts left as `[MISSING: ...]`.

What the document check should say: no errors for any client. The only note you may see is "company stamp could not be confirmed" on a letter.
The app reads a letter as text and cannot see a stamp picture, although the letters do carry one. That is a known limit of the app.

## Decisions made on purpose
- School (higher secondary) education is not in the CVs. The app's cross-check treats every CV education line as a university claim and
  would raise a false error for a school line.
- Pay is written in "SC" (Sample Currency) so no real country or currency is implied.
- A has no letter and no job on purpose: it tests the academic-only path. B and C test one or two employers with complete letters.
- C has two transcripts so that each one gets its own "last 3 semesters".

## Rebuild and check (Python from the project's `.venv`)
```
.venv\Scripts\python.exe sample_clients\_generator\build.py          (all) or build.py a / b / c
.venv\Scripts\python.exe -I sample_clients\_generator\verify.py      checks every file
```
`verify.py` reads every file with the app's own reader (no model call), checks ASCII text, a text layer on every PDF page, nothing off the page,
alt text on report pictures, 3+ figures per project, the CV naming each project, and `extract.cross_check` on the expected profile.
