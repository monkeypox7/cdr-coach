# Target flow (one app)

```mermaid
flowchart TD
  A[New case] --> B[Intake: 4 slots + notes]
  B --> C{Transcript and CV present?}
  C -- No --> B
  C -- Yes --> D[Extract into Case Profile]
  D --> E[Review and fix profile; cross-checks]
  E --> G1{G1 TL: transcript + CV verified}
  G1 -- No --> E
  G1 -- Yes --> F[Project candidates from client's real material, last 3 semesters first]
  F --> H{3 real candidates?}
  H -- No --> Q[Questions for client; get more real details]
  Q --> F
  H -- Yes --> I[Gap questions -> Fact Sheet per CE]
  I --> J[Own-work attestation per CE]
  J --> G2{G2 TL: own projects + documents verified}
  G2 -- No --> I
  G2 -- Yes --> K[CE workspace: outline, client text, live checks]
  K --> L[Sources tab: papers, standards, files]
  K --> G3{G3 TL: work-based project matches reference letter}
  G3 -- No --> K
  G3 -- Yes --> G4{G4 TL: final CE QA}
  G4 -- No --> K
  G4 -- Yes --> X[Export docx + sources + checks report]
```

## What changed vs the current flow
| Today | In the app |
|---|---|
| PM sends files, human reads transcript/CV | 4 upload slots, extraction, cross-checks, editable profile |
| TL verify 1 | Gate G1 |
| Search outside projects on Google, confirm with designers | Removed. Only the client's real projects, those tied to the last 3 semesters of the transcript first (client flowchart: prioritize semester 6, 7 and 8 subjects). Gap -> questions to the client |
| TL verify 2 and 3 | Gate G2 (own work + attestation) |
| ChatGPT prompts per section | Questions, outline from facts, live rule checks, feedback |
| Sources not tracked | Sources tab with files, links, who verified |
| TL verify 4, internal QA | Gates G3 and G4 |
| Submit to EA, wait | Export. Submission and EA comments stay outside the app (phase 2 for comments) |
