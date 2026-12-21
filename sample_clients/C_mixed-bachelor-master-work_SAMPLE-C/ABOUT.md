# Client C - Test Client Charlie (code SAMPLE-C)
**Type:** MIXED. Bachelor + master's (TWO transcripts), a master's research thesis, a bachelor final-year design project and a current work
project; two employers and two letters (one for the current job, end date "present"). All people, firms, places and numbers are invented.

## What is in this folder (4 upload slots)
| Slot | File | Notes |
|---|---|---|
| Transcript 1 | `transcript/C_transcript_Bachelor_Granite-Peak-Technical-University.pdf` | Granite Peak Technical University, Bachelor of Engineering (Mechanical Engineering), 2013-2017, 8 semesters, 130 credit hours, CGPA 3.40, student ID GPT-13-0861. Text layer. |
| Transcript 2 | `transcript/C_transcript_Master_Harborview-University.pdf` | Harborview University, Master of Engineering (Thermal and Energy Systems), Aug 2020 - Jul 2022, 4 semesters, 55 credit hours, CGPA 3.28, student ID HBU-20-0112. Text layer. |
| Resume | `resume/C_resume_Test-Client-Charlie.docx` | Two education lines (one per transcript, no school lines). Two jobs, one entry each: Eastgate Thermal Power Company Ltd. (7 Aug 2017 - 31 Jul 2020) and Summit Energy Consultants Pvt. Ltd. (5 Sep 2022 - present). |
| Letter 1 | `letter/C_letter_Eastgate-Thermal-Power_experience-certificate.docx` | Eastgate Thermal Power Company Ltd.; 7 Aug 2017 - 31 Jul 2020; issued 18 Aug 2020; signed by Ms. Alma Fictionova, Station HR Manager. Complete (9 of 9 checks, 6 duties). |
| Letter 2 | `letter/C_letter_Summit-Energy-Consultants_current-employment.pdf` | Summit Energy Consultants Pvt. Ltd.; 5 Sep 2022 to date (still employed); issued 20 Nov 2026; signed by Mr. Desmond Sampleford, Managing Director. Complete (9 of 9 checks, 7 duties). Stamp and signature are pictures. |
| Project | `project/P1...`, `P2...`, `P3...` | One folder per project: a report, PNG figures (also embedded in the report) and a supporting file. |
| Details box | `details_box.txt` | Paste into the details box. |

## Expected projects (3 real projects from 3 sources, so no transcript-only filler)
Last 3 semesters of EACH transcript come first: bachelor = 6, 7, 8; master = 2, 3, 4.
| CE | Project | Kind / scope / solo | Source type | Linked transcript subject |
|---|---|---|---|---|
| 1 | Master's thesis: twisted-tape inserts, CFD + rig (CFD and Experimental Study of Heat Transfer Enhancement by Twisted-Tape Inserts in a Double-Pipe Heat Exchanger) | research / LARGE / solo with supervisor, co-supervisor and lab technician | academic - master | Thesis II (sem 4) and Thesis I (sem 3) of the master transcript (both in its last 3 semesters) |
| 2 | Waste heat recovery unit for a 500 kVA diesel generator | design / medium / team of 3 (client = thermal design lead) | academic - bachelor | Project II (Final Year Project) (sem 8) of the bachelor transcript (last 3: 6, 7, 8) |
| 3 | Energy audit and steam system improvement, textile dyeing mill | other (audit and analysis) / medium / team of 4 (client = lead energy engineer) | work - current job at Summit Energy Consultants Pvt. Ltd. | none (work project; Letter 2 is the employer letter) |
Employment 1 (Eastgate Thermal Power Company Ltd.) has a complete letter but no project in this client's files, so the app only checks that letter; it must not invent a work CE from it.

## Key facts to check that the drafts never invent or change
**P1 thesis** (PDF + TXT data log, 2 Aug 2021 - 8 Jul 2022, 11 months, Harborview University, Harborview; supervisor Prof. Henrik Samplewood, co-supervisor Dr. Priya Mockfield, technician Mr. Tobias Rigman):
copper tube 19 mm ID, 1.5 m test length, water, Re 5,000-20,000, twist ratio y = 3, 4, 5 (tape 18.8 mm x 0.8 mm aluminium, H = 56.4, 75.2, 94.0 mm);
Dittus-Boelter + Blasius reference; ANSYS Fluent, SST k-omega, 12 inflation layers (first layer 10 um), y+ 0.6 (plain) to 1.1 (y = 3), 4 meshes, mesh 3 = 1.62 million cells, plain-tube CFD within 7.5 percent of the correlation;
Nu ratio 1.54-2.01, f ratio 1.95-3.13, TPF 1.19-1.43, best at y = 3, Re 5,000 (experiment 1.40, CFD 1.43).
Problems: (1) CFD divergence, skewness 0.97 -> 0.82 (tape 0.1 -> 0.8 mm, 12 inflation layers, skewness limit 0.85); (2) heat balance error 12.3 -> 4.1 percent (annulus insulation + thermocouple calibration, offsets -0.30 to +0.40 K).
Creative idea: periodic single-pitch CFD model, 14.0 h -> 2.1 h per case (85 percent less), about 286 h saved over 24 cases.
Standards: ASME V&V 20, ISO 5167-2, ISO/IEC Guide 98-3. Expanded uncertainty (k = 2): Nu 4.7 percent, f 4.9 percent.

**P2 waste heat recovery unit** (DOCX + TXT calculation summary, 8 Aug 2016 - 26 May 2017, about 10 months, Granite Peak Technical University, team of 3, client = thermal design lead; teammates Bikram Draftwell (mechanical design, drawings) and Layla Costwright (cost); supervisor Dr. Ingrid Fakestad; industry contact Mr. Oskar Fieldman):
500 kVA (400 kW) diesel generator, exhaust 0.60 kg/s at 480 deg C cooled to 180 deg C, Q = 199.8 kW, water 60 -> 90 deg C at 1.59 kg/s, LMTD 229.1 K, U 45 W/m2K, F 0.95, required area 20.4 m2;
final: 22 rows inline, 5 mm fin pitch, 38 mm tubes with 16 mm fins, 21.6 m2, gas-side pressure drop 2.4 kPa (limit 3 kPa), payback 2.3 years, capital cost 51,000 SC.
Problems: (1) first design staggered 3 mm = 3.9 kPa -> inline 5 mm = 2.4 kPa; (2) acid dew point about 150 deg C (0.5 percent sulfur), exit gas raised 90 -> 180 deg C, recovery 260 -> 200 kW.
Creative idea: bypass diverter damper controlled by exit gas temperature (part-load bypass at 100/75/50 percent load: 3.5/11.9/23.9 percent).
Standards: ISO 3046-1, ISO 8528-1, ASME Section VIII Division 1 (tube thickness 0.16 mm + 1.5 mm allowance, relief valve 0.9 MPa, hydrotest 1.3 MPa).

**P3 energy audit** (PDF + TXT test data, 5 Dec 2022 - 28 Apr 2023, about 5 months, current job Summit Energy Consultants Pvt. Ltd., client mill Lakeside Textile Dyeing Mill, team of 4, client = lead energy engineer; teammates Hannah Gridley, Omar Voltwright, Priyanka Datafield; reviewed by Mr. Desmond Sampleford, mill maintenance head Mr. Tariq Gearwell):
8 TPH three-pass fire-tube oil-fired boiler, 10 bar(g); efficiency 80.2 -> 85.8 percent (O2 7.5 -> 4.0 percent, exit gas 240 -> 170 deg C, indirect method, ASME PTC 4);
condensate return 30 -> 75 percent, blowdown 6.5 -> 2.5 percent with flash heat recovery (23 kW), 31 of 186 traps failed open;
fuel 430 -> 359.6 kg/h (16.4 percent), net saving 256,148 SC/year, investment 317,000 SC, payback 14.9 months.
Problems: (1) steam meter 14.0 percent below the fuel balance (wet steam, dryness 0.970, no straight run) -> feed water and tank level cross-check, meter moved; (2) condensate contamination risk from the dye house -> conductivity monitor (50 uS/cm) and dump valve.
Creative idea: blowdown flash vessel (1.3 bar(a)) with a plate heat exchanger for make-up water. Standards: ASME PTC 4, ISO 50001, ISO 50002.

## What a correct run should show
- Document check: NO cross-check errors. The only note you may see is "company stamp could not be confirmed" for a letter: the app reads a letter as text and cannot see a stamp picture, but both letters do carry a stamp image (known app limit, not a file defect). Two education entries (one per transcript), each with all its semesters (bachelor 1-8, master 1-4); CV claims match the transcripts' universities and years; employment periods do not overlap; both letter periods lie inside the CV periods; the second letter's end date is "present".
- Both letters complete (all 9 checklist items true: letterhead, employment type, pay rate, period, job title, signature with email and phone, stamp, issue date, at least 5 duties).
- Project picker: the 3 projects above. P1 is tied to the master transcript's last 3 semesters (2, 3, 4), P2 to the bachelor transcript's last 3 (6, 7, 8); P3 is a work project. Each transcript has its own last 3 semesters.
- Source type decides the organisation name: P1 = Harborview University, P2 = Granite Peak Technical University, P3 = Summit Energy Consultants Pvt. Ltd. (from the CV).
- Figures: standalone PNG files have descriptive names; the same pictures are embedded in each report with captions (and alt text in the DOCX).
- Per CE: only facts from these files. Anything not written here (for example the supervisor of P3, or a standard not listed) must stay `[MISSING: ...]`.
