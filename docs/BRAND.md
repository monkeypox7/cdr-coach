# CE Coach brand and look

Rules for the finished look of the app in `ui_next/`. The values here are read from `ui_next/style.py`, `ui_next/icons.py` and `ui_next/app.py` (checked 2026-12-17, after the contrast fix, the single green, orange for Stopped, the inside focus ring, the navy primary colour, lime in place of amber, the flat stat strip, the file-plus and rotate-cw button icons, level tags, the placed figure, the Albert Sans markdown rule and the second round of size fixes). The design brief behind them is [DESIGN.md](../DESIGN.md) at the repo root. If a value in this file and in `style.py` differ, `style.py` wins and this file is wrong. Fix it.

See it: open `docs/brand-sheet.html` by double click. It uses the same CSS and the same class names as `style.py`.

Rules that are written here and are not in `style.py` are marked **(rule here)**: logo minimum size, clear space, the reversed mark on navy.

---

## 1. Name and logo

- Name: **CE Coach**. Two capital letters, a space, a capital C. Never "CE-Coach", "CECoach", "Ce Coach". It is short for the coach that prepares Career Episodes.
- Mark: a navy (#1F4B7A) rounded square (32 x 32 box, corner radius 9) holding a white page with a folded top-right corner and a navy check. Source: `MARK` in `style.py`.
- Wordmark: the name set in Schibsted Grotesk 800, 19 px, ink colour, next to the mark with a 10 px gap (sidebar `.brand`).
- Lockup in the app: 30 px mark, 10 px gap, 19 px name. It sits in a 56 px high row (`.brand`, 10 px side padding) that shares its line with the sidebar collapse button at the right; the mark lines up with the nav icons below it.
- On white or soft gray: the standard mark.
- On navy: the reversed mark, white square with a navy page and a white check, and a white name (8.95:1). **(rule here)**
- Smallest size: 16 px. The check stroke is 2 of 32 units, so it is 1 px at 16 px. **(rule here)**
- Clear space: 1/3 of the mark width on every side. At 30 px that is 10 px, the same as the gap to the name. Nothing else enters it. **(rule here)**
- Never: stretch it, recolour it, add a shadow, put it on a busy photo, rotate it, or draw the name in another font.
- Favicon: `ui_next/static/favicon.png`.

## 2. Voice and copy

From `PRODUCT.md`: plain, short English for a team that reads English as a second language. No emojis. No decorative dashes. No AI-sounding copy. The main screens never name the AI vendor, a model or a token count.

Rules:
1. Short sentences. One idea each. Everyday words.
2. Say what happened, then what to do next.
3. No hype, no exclamation marks, no jokes.
4. Errors in plain words. No codes, no class names, no stack text.
5. Use the client code (PS-0011), never a client name.
6. Draft text is written only from the client's facts. A missing fact is a visible blank ("Fill in"), never invented text.

Six pairs. The "Do" lines are real copy from the app. The "Don't" lines are made up to show the mistake.

| Rule | Do (real copy) | Don't |
|---|---|---|
| Short and plain | Use the code, never the name | Please ensure that you refrain from entering the personal name of the client. |
| No hype | Drafts already written are kept. | Great news! Your drafts are safe and sound! |
| Next step | No client matches 'PS-99'. Check the code, or search with only the digits. | No results found. |
| Errors in plain words | The file could not be prepared. Please try again. | Error 500: DocxBuilder.render() failed. |
| Hide the engine | This can take a few minutes. You can open Client reports meanwhile; the drafts keep being written. | The AI model is generating 8,200 tokens. Please wait. |
| No AI-sounding copy | Each draft must be read by the applicant and restated in their own words. | Unlock seamless, AI-powered Career Episodes in seconds. |

Labels: sentence case ("Generate three drafts", "Start another report"). Download labels end with the file type in brackets: "Download CE 1 (.docx)", "Download all 3 (.docx)".

## 3. Colour

One family has three values.
- **Tint**: the soft fill (tags, panels, tiles, callouts).
- **Strong**: icons and solid shapes (the "now" step circle, bar fill, ring).
- **Dark**: text on the tint.

### 3.1 Roles

| Family | Tint | Strong | Dark | Role |
|---|---|---|---|---|
| Brand (navy) | #E7EDF5 | #1F4B7A | #163A5F | Primary action, "Up next", "Writing", focus ring, links. Also a client avatar hue. |
| Green | #DFF4E7 | #1A7F4B | #146C3F | Done, Written, Drafted. The finished step circle and its line use the same strong value. |
| Rose | #FFE8EA | #E5484D | #B42318 | Review required when the worst flag is critical, the Critical level tag, Failed, Cancel text. |
| Lime | #EEF6C4 | #6F8600 | #4A5700 | A blank to fill ("Needed", "Fill in") and warning callouts. A highlighter-pen yellow-green. It replaced amber on 2026-12-17. |
| Orange | #FFE9D6 | #F76B15 | #9A3B00 | Stopped everywhere (tag, panel, bar, step ring), Stopping, Partly done, Not written, the High level tag, Review required when the worst flag is high. |
| Sky | #E1F0FF | #2F80D1 | #0A5AA6 | Figure slot and placed figure frames, "figure slots open" tile, Documents step. Also a client avatar hue. |
| Violet | #F0E9FD | #8157E0 | #5233A8 | Identity only: client avatar, Details step, section icon. |
| Pink | #FDE7F1 | #D6409F | #A32463 | Identity only: client avatar, Generate step, CE 3 chip, section icon. |
| Teal | #DAF3EF | #14A090 | #0B655E | Identity only: client avatar, CE 2 chip, section icon. |
| Gray | #EEF0F4 | #8B93A3 | #4A5160 | Neutral: Optional, No drafts, "Still needed" chips, the Low level tag, Review required when the worst flag is low. |

Rules:
- **Violet, pink, teal, brand and sky as identity hues carry no state meaning.** A client's avatar colour comes from its code (one of brand, sky, violet, pink, teal). The same five colour the section icons in a draft. CE 1, CE 2 and CE 3 chips are brand, teal, pink.
- State always has words. A colour never carries a state alone.
- **Stopped is orange everywhere**: the tag, the run panel, the bar, the results divider and the step ring. Lime is only for a blank to fill and for warning callouts.
- **How serious a flag is** (see 7) uses rose, orange and gray. It does not use new colours.

### 3.2 Neutrals and tokens

| Token | Hex | Use |
|---|---|---|
| ink | #1B1F2A | Text, numbers |
| ink2 | #4A5160 | Body copy, hints |
| ink3 | #667085 | Meta text, placeholders |
| bg | #FFFFFF | Page |
| soft | #F6F7F9 | Sidebar, empty state, secondary hover |
| soft2 | #EEF0F4 | Hover, paragraph numbers, disabled primary |
| line | #E7E9EE | Hairlines |
| line2 | #D5D9E1 | Field and secondary button border |
| brand-x | #163A5F | Primary hover, links, selected tab |
| orange, orange-t, orange-x | #F76B15, #FFE9D6, #9A3B00 | Same as the orange family; `:root` tokens used by the stopped step, panel and bar |

Other fixed values: primary border #143555 (hover #0F2A45), Cancel border #F6C4C7, slot border #8FC3F2, draft page shadow `0 1px 2px rgba(16,24,40,.05), 0 8px 28px rgba(16,24,40,.07)`.

### 3.3 One green

`HUES["green"]` strong and the token `--green` are both #1A7F4B. It is used for icons on the green tint, the finished step circle, the green step line and any solid green fill. White on #1A7F4B is 5.02:1.

### 3.4 Contrast (WCAG 2.2)

Text needs 4.5:1. Icons and shapes need 3:1. Computed from the hex values above with the WCAG relative-luminance formula.

Text pairs in use:

| Pair | Ratio | Result |
|---|---|---|
| ink on white | 16.46 | pass |
| ink on soft | 15.35 | pass |
| ink on any tint (lowest: violet) | 13.93 | pass |
| ink2 on white | 7.96 | pass |
| ink2 on soft | 7.43 | pass |
| ink2 on brand, green, rose, lime tint (hint text) | 6.76 to 7.06 | pass |
| ink3 on white (meta, placeholder) | 4.97 | pass |
| ink3 on soft (nav label) | 4.64 | pass |
| Dark on tint: brand | 9.88 | pass |
| Dark on tint: violet | 7.41 | pass |
| Dark on tint: gray | 6.98 | pass |
| Dark on tint: lime | 7.01 | pass |
| Dark on tint: sky | 5.98 | pass |
| Dark on tint: pink | 5.98 | pass |
| Dark on tint: orange | 5.96 | pass |
| Dark on tint: teal | 5.94 | pass |
| Dark on tint: rose | 5.63 | pass |
| Dark on tint: green | 5.62 | pass |
| white on brand (primary button) | 8.95 | pass |
| white on brand-x (primary hover) | 11.64 | pass |
| brand-x on white (link, selected tab) | 11.64 | pass |
| brand-x on brand tint | 9.88 | pass |
| Cancel text #B42318 on white | 6.57 | pass |
| white on #1A7F4B (finished step) | 5.02 | pass |
| green dark on brand tint (done phase label) | 5.49 | pass |
| ink2 on brand tint (pending phase label in the running panel) | 6.76 | pass |
| ink2 on soft2 (paragraph number badge, 12 px) | 6.98 | pass |
| Level tag text at 12 px: Critical (rose), High (orange), Low (gray) | 5.63, 5.96, 6.98 | pass |
| ink on white (review reason text, 14 px) | 16.46 | pass |
| sky dark on sky tint (placed figure caption, "Figure n") | 5.98 | pass |
| ink3 on soft2 (disabled primary button text) | 4.36 | below 4.5, allowed: disabled controls are exempt |

Icon and shape pairs (3:1):

| Pair | Ratio | Result |
|---|---|---|
| brand strong on white (focus ring, 2 px inside the button edge) | 8.95 | pass |
| brand strong on soft (focus ring in the sidebar) | 8.35 | pass |
| white ring on brand (focus ring on the primary button) | 8.95 | pass |
| white on brand, sky, violet, pink strong (the "now" step icon) | 8.95, 4.09, 4.80, 4.12 | pass |
| strong on tint: brand 7.60, green 4.36, violet 4.07, lime 3.66, sky 3.53, pink 3.51, rose 3.35 | 3.35 to 7.60 | pass |
| strong on white (stat strip icons): green 5.02, lime 4.13, sky 4.09, rose 3.91 | 3.91 to 5.02 | pass |
| strong on tint: teal | 2.79 | below 3 |
| strong on tint: gray | 2.71 | below 3 |
| strong on tint: orange | 2.53 | below 3 |
| field border line2 on white | 1.41 | below 3 |

The icons below 3:1 are always next to a text label, so the meaning is not lost. The orange icon is the faintest. A text field has no other boundary than its border, so its low border contrast is the one real gap here (hover and focus use darker colours). Both are known gaps that were left as they are on purpose (see 14).

## 4. Type

Three families, self-hosted in `ui_next/static/fonts/` (woff2, Latin). No CDN.

| Family | Weights | Used for |
|---|---|---|
| Schibsted Grotesk | 800, 700 | Headings, step titles, stat numbers, avatar letters, the name |
| Albert Sans | 400 to 700 (650 and 550 are used) | Every control, label, tag, hint, nav, tab |
| Literata | 400, plus italic | Draft paragraphs only, on the white page |

Fallbacks: interface `"Segoe UI", system-ui, sans-serif`; headings fall back to Albert Sans; draft falls back to Georgia. Numbers use tabular figures (`font-variant-numeric: tabular-nums`) everywhere. Letter spacing is 0 except display sizes, which tighten.

Size scale (all from `style.py`):

| Role | Selector | Font, size / line | Spacing |
|---|---|---|---|
| Page title | `.title` | Schibsted Grotesk 800, 34 / 1.1 | -.015em |
| Client name, draft title | `.who h2`, `.paper h3` | Schibsted Grotesk 800, 30 / 1.1 | -.015em |
| Stat number | `.stat b` | Schibsted Grotesk 800, 26 / 1 | |
| Empty title | `.empty b` | Schibsted Grotesk 800, 21 / 1.2 | |
| Step title, run heading | `.st h2`, `.run .rh` | Schibsted Grotesk 700, 20 / 1.25 | -.005em |
| Section title | `.sec h4` | Schibsted Grotesk 700, 18 / 1.3 | -.005em |
| Name in sidebar | `.brand` | Schibsted Grotesk 800, 19 / 1 | |
| Lede | `.lede` | Albert Sans 400, 16 / 1.55, max 60ch | |
| Interface base | body | Albert Sans 400, 15 | |
| Tab, running line | `stTab p`, `.nowline` | Albert Sans 650 / 400, 15 | |
| Body, meta, cells, callout | `.meta`, `.cell`, `.callout` | Albert Sans 400, 14 / 20 (callout 21) | |
| Button, field label, slot label | `button p`, `label` | Albert Sans 550 (button) or 650, 14 | |
| Hint, saved files | `.hint`, `.saved` | Albert Sans 400, 14 / 20 | |
| Time stamp, Downloaded | `.act .at`, `.got` | Albert Sans 400 (650 for Downloaded), 13 / 19 | |
| Review reason | `.why li` | Albert Sans 400, 14 / 20, ink | |
| Tag | `.tag` | Albert Sans 650, 12.5 / 1 | |
| Level tag | `.why .tag` | Albert Sans 650, 12 / 1 | |
| List column header | `.lh` | Albert Sans 700, 13 / 16 | |
| Nav label | `.navlabel` | Albert Sans 700, 11.5 / 16, uppercase | +.04em |
| Paragraph number | `.pn` | Albert Sans 700, 12 / 20 | |
| Draft paragraph | `.sec p.par` | Literata 400, 17 / 1.75, max 70ch | |

All text the app writes as markdown (paragraphs and list items) is Albert Sans. One rule in `style.py` sets it: `.stApp [data-testid="stMarkdownContainer"] :is(p,li)`. Draft paragraphs override it with Literata. `.lede` and `.saved` keep their gap as padding-top, not margin.

On screens 900 px or narrower the page title drops to 28 px.

## 5. Icons

- **Lucide only** (https://lucide.dev, ISC licence). No emojis. No coloured dots standing in for a status.
- Grid 24, stroke 2, round caps and joins, `currentColor` (the icon takes the text colour). Fill none.
- Sizes: **14** in tags and chips, **16** in buttons, activity rows, the own-work line and the Downloaded text, **18** in step circles, callouts, phases and the sidebar nav, **22** in the stat strip, **20** in the figure slot. A few fixed exceptions: 17 in the section icon tile, 22 in the empty-state tile, 13 in the avatar tile of a list row.
- Always `aria-hidden`: an icon repeats what the words say. Never use an icon alone for meaning.
- A new icon goes into `ui_next/icons.py` (inner markup only) and is drawn with `style.icon(name, size)`. Add one only when a screen needs it. `icons.py` holds only icons a screen uses: nine unused ones (clock, chevron-right, upload, hourglass, search, ban, file-x, x) were removed on 2026-12-17, and sparkles on the same day when it was replaced by file-plus. rotate-cw came back for Try again, search for the no-match message, chevron-right for the client list rows, and book-open and external-link for Sources.- Icons in use for state: check (done), circle-check (Done), loader-circle (working, spins), triangle-alert (review, warning), circle-alert (failed), circle-stop (stopped), pencil-line (blank), image (figure), file-check (drafts written), file-plus (make drafts), rotate-cw (try again), search (no match), download.

## 6. Buttons

- One size: **36 px** high, 8 px radius, 14 px label (weight 550), padding 0 14 px, 8 px gap, **icon on the left**.
- **One primary button per view.**

| Kind | Look | Used for |
|---|---|---|
| Primary | Navy fill, white text, 1 px #143555 border, inset top highlight, soft navy shadow. Hover #163A5F. Disabled: soft2 fill, ink3 text. | Generate three drafts, Open the drafts, Make the first report |
| Secondary | White, 1 px line2 border, hairline shadow. Hover soft fill and a darker border. | Start another report, Download (.docx) |
| Ghost | No border, no fill. Hover soft2. Left aligned, 34 px. | All clients (back), recent clients in the sidebar |
| Danger | Secondary shape with rose text and a rose border. Hover rose tint and a rose border. | Cancel only |

- Press: 1 px down and 1.5 percent smaller, 140 ms.
- Disabled buttons stay visible. The reason sits above them ("Still needed: a transcript").
- **Focus is drawn inside the button, never as an outline outside it**: 2 px navy on secondary, ghost and download buttons (the border turns navy too), 2 px white on the primary, 2 px rose on Cancel. Text boxes keep their outside ring. Tabs and the sidebar view radio use the same inside ring.
- Icons: Generate three drafts and Make drafts for {code} = file-plus, Try again and Generate again = rotate-cw (the button has its own key, `retry`), Cancel = circle-stop, Open the drafts = file-check, Start another / Make the first report = plus, back = arrow-left, downloads = download.

## 7. Tags

- 24 px high, 8 px radius, 12.5 px text at 650, **tint fill, dark text, icon 14 px in the strong colour**, 6 px gap, padding 0 10 px 0 8 px.
- Every state tag in a panel, a list or a row has an icon. Plain tags (no icon): Up next, Optional, No drafts, the "Still needed" chips, the level tags and the CE chips. In a step header the tag is plain too (Up next, Optional, Stopped, Failed, Ready), except Done, which has a check.
- Shape never changes between states, only colour, icon and words.
- In a run panel header the tag sits on a white pill (white at 85 percent) so it stays visible on the tinted panel.
- **Source tags** (`.src`) are the quiet exception to the rules above: grey text (ink3), 1 px line border, no fill and no hue, 22 px high, 7 px radius, 12 px text at 550, a 13 px icon, up to 220 px wide with an ellipsis. They sit beside a section title in a draft, one per reference it cites: a Paper tag (book-open) or the standard's code (file-search), at most four, then a "+n" tag. They never use a state colour, so they stay quieter than a review flag.

| State | Tone | Icon | Text |
|---|---|---|---|
| Up next | brand | none | Up next |
| Writing | brand | loader-circle, spinning | Writing |
| Done, Written, Drafted, Saved, "3 files" | green | circle-check or check | Done, Written, Drafted, Saved |
| Review required (section tag, worst flag critical) | rose | triangle-alert | Review required |
| Review required (section tag, worst flag high) | orange | triangle-alert | Review required |
| Review required (section tag, worst flag low) | gray | triangle-alert | Review required |
| Failed | rose | circle-alert | Failed |
| Blank needed | lime | pencil-line | Needed |
| Stopped | orange | circle-stop | Stopped |
| Stopping | orange | loader-circle, spinning | Stopping |
| Partly done, Not written | orange | triangle-alert | Partly done, Not written |
| Optional, No drafts, Still needed | gray | none | Optional, No drafts, a transcript |
| CE 1, CE 2, CE 3 | brand, teal, pink | none | CE 1 ... |

**Level tags** say how serious one review flag is. They are smaller than a state tag (20 px high, 12 px text, 62 px minimum width, text centred, no icon) and sit before the reason text. The meaning is set by the backend (`app/core/draft.py`):

| Level | Tone | Means |
|---|---|---|
| Critical | rose | Could be wrong or risky: an empty section, a number that is not in the Fact Sheet, a rules error |
| High | orange | Needs the client's fact: a blank, a figure slot with no image |
| Low | gray | Minor |

The section's **Review required** tag takes the colour of its worst level. In the client list the count in "To review" is followed by a level tag with the client's worst level, and the State tag is always a neutral gray "Review required", so the level tag alone carries the severity. Reasons are listed most serious first.

## 8. Step line (New report)

- Three steps and one Generate: **Client, Documents, Details, Generate.** No separate confirm step. The own-work confirmation is **one line above the Generate button**: "By generating, you confirm the projects are the client's own work. The client must read every draft and restate it in their own words."
- Each step is a 36 px icon circle on a 2 px vertical line, with the title (20 px) and a one-line hint beside it, and a tag at the right.
- Circle hues: Client brand, Documents sky, Details violet, Generate pink. These are step identity, not state.

| State | Circle | Line below | Tag |
|---|---|---|---|
| Wait | Tint fill, strong-dark icon | gray | none |
| Now | Solid strong fill, white icon, 5 px tint halo | gray | Up next |
| Done | Green (#1A7F4B) with a white check. The check pops in (380 ms). | turns green | the value, with a check, e.g. PS-0011 |
| Optional | as Wait | gray | Optional |
| Stopped | orange tint, 2 px orange ring | gray | Stopped |
| Failed | rose tint, 2 px rose ring | gray | Failed |

Step copy:
- Client: "Use the code, never the name"
- Documents: "PDF, DOCX, JPG, PNG or TXT"
- Details: "Anything the documents do not say"
- Generate: "Three drafts to review"
- Own-work line: 13.5 px, ink2, shield icon in navy, 64ch wide, 14 px above and 24 px below.
- Page: title "Make a new CE report", lede "Three short steps and one button. Each circle turns green when its part is done."

## 9. States and exact copy

All text below is from `ui_next/app.py`. `{code}` is the client code. Panels are soft cards, 16 px radius, on the state tint.

| State | Panel and tag | Copy |
|---|---|---|
| Running | Brand-tint panel. Tag "Writing" (spinning). Moving striped bar with `role="progressbar"`. Phases: Read the documents, Read the facts, Write the drafts. Time as 00:00. | Heading: "Drafts for {code}". Hint: "This can take a few minutes. You can open Client reports meanwhile; the drafts keep being written." Button: Cancel. |
| Stopping | Same panel. Tag "Stopping" (orange, spinning). Cancel is disabled. | "Stopping after the current step. Drafts already written stay." |
| Done | Green panel. Tag "Done", then "Took 04:08" at the right. A one-line total, then one row per draft: CE chip, title, "Written" tag, "{n} section(s) to review" or "Nothing flagged". | Heading: "Drafts ready for {code}". Total: "{n} sections to review across the three drafts." (or "Nothing is flagged in any of the three drafts."). Note with a shield icon: "Each draft must be read by the applicant and restated in their own words." Buttons under the panel, side by side: "Open the drafts" (primary), "Start another report". |
| Partly done | Orange panel. Tag "Partly done" (orange), "Took 03:40" at the right. Rows that were not written carry a "Not written" tag and the reason. The shield note and the two buttons are the same as Done. | Heading: "{n} of 3 drafts written". Warning when a draft rests only on a transcript subject: "CE 3 is based only on a subject on the transcript. The client has not described the project yet. Add it in the details, then generate again." |
| Stopped | Orange panel. Tag "Stopped", "Took 02:15" at the right. Bar stays orange where it stopped (no stripes). Then one row per draft: CE chip, title and a green "Saved" tag, or "Not written." with an orange "Not written" tag. | Heading: "Drafts for {code}". Line: "Drafts already written are kept. This client has {n} of 3 drafts saved." Note with a rotate-cw icon: "Press Generate again at the bottom of this page to write all three. Earlier drafts are replaced as each one is written." Button (at the bottom of the form, key `retry`): "Generate again". |
| Failed | Rose panel, `role="alert"`. Tag "Failed". The cause sits in a white box with a circle-alert icon. Two short notes with icons. | Heading: "No drafts were written". Cause: the plain error. Notes: "Your documents and details are still here." and "Fix what the message says in the steps below, then press Try again at the bottom of this page." Button (at the bottom of the form, key `retry`): "Try again". |
| Empty (no clients) | Soft gray block, 18 px radius, navy icon tile. | Title "No clients yet". Text "A client appears here after you make the first report." Button "Make the first report". |
| Empty (client has no drafts) | Same block. | Title "No drafts yet for {code}". Text "Add the documents and details, then generate." Button "Make drafts for {code}". |
| No match (search) | Not a callout. A hairline under the search box, a gray search icon tile, a bold title, one hint line and a "Clear search" button (secondary). No fill. | Title: "No client matches \"{text}\"". Hint: "Check the code, or search with only the digits, for example 0011." Button: "Clear search" (empties the box and shows the whole list again). |
| Code not valid | Not a callout. A field message under the box (rose text 13.5 px, circle-alert icon, `role="alert"`). The box gets a rose border and a rose halo. The Client step circle turns rose and its tag says "Check the code". | "Use a client code like PS-0011 or AD-556: letters, a dash, then numbers. Do not type the client's name." |
| File could not be built | Rose callout. | "The file could not be prepared. Please try again." |
| Activity empty | Plain meta line. | "Nothing yet." |
| After a download | Green text with a check, beside the button. | "Downloaded 15:02" (time today) or "Downloaded 16 Dec". |

Generate button label: "Generate three drafts", then "Generate again" after a stop, "Try again" after a failure. It is disabled until there is a valid client code, a transcript and a resume or CV. While disabled, a "Still needed:" line shows gray chips ("a client code", "a transcript", "a resume or CV"). When ready: "Ready. This writes three drafts and creates this client." (or "...and replaces the earlier ones for this client.")

Draft page (client page, tab per CE):
- White page, 18 px radius, soft lift shadow, 40 / 48 px padding.
- Title (30 px), "Career Episode {n}", a callout with the note that the applicant must restate it in their own words.
- Each section: coloured icon tile (32 px), section title, and a **Review required** tag at the right when it needs a human look (rose, orange or gray by the worst level). Under it a short list of reasons, most serious first: a **level tag** (Critical, High, Low), then the reason in 14 px ink.
- Paragraphs: Literata 17 px, each with a small grey number badge.
- A missing fact is a **Fill in** chip inside the sentence (lime tint, lime ring, pencil-line icon): "Fill in: {what is missing}".
- A figure is a **figure slot**: sky block, dashed border, image icon tile, "Figure {n}" and what the image shows. It only points to the client's own file.
- When the client's own image is found, the slot becomes a **placed figure**: the same sky tint with a solid border, the image (up to 420 px high, on white), and a caption with "Figure {n}" and the file name (for example grip-render.png). Both frames line up with the paragraph text (the paragraph already has a 44 px number gutter).
- Never fake or generate a figure.

**Sources** (a tab of its own on the client page, key `srcpick_{client id}` for the file list; added 2026-12-17; the third round made it a tab between CE 3 and Activity, labelled "Sources (n)" with n = distinct client files plus references of all three episodes; no Sources tab when there are none). It never opens a new page or a dropdown, and nothing sits under the draft. Reference material only. None of it is written into the Word file, and the tab says so.
- Head: the line "For reference only. None of this is added to the Word file." (grey 13 px).
- **From the client's files** (with a count badge): a list on the left, one row per file (name in bold, "Used in CE 1, CE 2" under it; the whole row picks it; the picked row has a brand tint and a 1 px brand ring). Nothing is read until a file is picked. The right side then shows the file name, what each episode took from it, a secondary "Download" button, and the file itself: a picture as an image, a Word file as a plain page (headings, paragraphs, tables; escaped; first 250 parts, 560 px high with its own scroll), a PDF the same way as page-by-page text (first 15 pages; a scan with no text says so), a text file as a code block (first 30,000 characters). A PDF is not shown in the browser's own viewer: Streamlit's `st.iframe` is sandboxed and Chrome refuses its PDF viewer there. A true page-picture viewer would need the `streamlit-pdf` package (not installed; ask first). A file that cannot be shown says why in plain words and points to Download. Picking redraws only this tab (a fragment), so the preview opens at once.
- The file names carry a kind line ("Word file, used in CE 1, CE 2"). Under 700 px of page width (a container query on the key `srcsplit`, so it counts the sidebar) the list goes above the preview, as a grid of 200 px+ cells that scrolls inside 264 px; the preview table then scrolls sideways instead of breaking words.
- **References** (with a count badge): one row each with a kind tag (Paper with book-open, Standard with file-search; 22 px, soft2 fill), the text, "CE {n}, cited in {section}", and links: Visit (papers) or Search (standards; a search for the code, never the document), with an external-link icon, plus a quiet grey PDF link only when a legal open-access PDF exists. Links are navy 13 px at 600, underlined on hover, with an inset 2 px navy focus ring, and are the only thing that opens a new tab (`target="_blank"`, `rel="noopener noreferrer"`).
- At 900 px or less the reference rows stack to one column.
- Polish rules learned 2026-12-17 (apply to every screen): (1) Streamlit sets `p{font-size:inherit}` on the markdown wrapper, which beats a one-class rule, so every small text class is written `.stApp p.name` (navlabel, lede, slotlabel, need, lh, meta, srchead, srcsub). (2) The navy focus ring is for the keyboard only: a small script (`pointer_mode()` in app.py, class `ptr` on `<html>`) hides it on the sidebar choices and the file list after a mouse click, and brings it back on the first key press. (3) At 640 px or less Streamlit stacks all columns, so the client list hides its header and shows each row as wrapped cells with a small label above each value.

**Document check** (`.chk`, added 2026-12-17). What reading the documents found, in plain words. A note only: it never blocks Generate and never changes a draft.
- Where: the status area at the top of New report once the documents are read (inside the run panel from about 40% progress, then under the result or stopped panel), and under the header of the client page.
- Look: a soft card (12 px radius, 1 px line), a clipboard-check icon, "Document check" and the counts ("2 to fix, 2 to look at"), a fold chevron. Each row: a tag ("Fix" rose for errors, listed first; "Look at" lime for warnings) and the message. A list of more than 5 starts folded.
- Nothing found: one quiet line with a green check, "Documents checked, nothing to fix." Documents not read yet: nothing is drawn.

## 10. Flow

1. **Sidebar** (264 px, soft gray): a 56 px logo row (mark and name, with the collapse button on the same line), two views (New report, Client reports), then "Recent clients" (up to 5, each with its avatar-coloured tile).
2. **New report**: title and lede, four steps on the step line, own-work line, one Generate button. While it runs, the run panel replaces the button and a working Cancel sits under it. On finish: result panel, "Open the drafts", "Start another report".
3. **Client reports**: title "Client reports", lede "Pick a client to read the three drafts and download them.", search box ("Search by client code, for example 0011"), then the client table (`.st-key-table`): a hairline header row and plain hairline rows (no outer box, no corner radius; the column headers line up with the row content). **Each row is one big button** (the code button stretches over the whole row, so a click anywhere opens the client), at least 60 px high, with a soft hover fill and a chevron-right (18 px, ink3) that turns ink and moves 2 px to the right on hover. Keyboard focus is an inset 2 px navy ring on the whole row. 10 clients per page; under the table "Showing a to b of n clients" with Previous and Next. **Live search:** the list narrows about 0.4 s after the person stops typing, without pressing Enter. Columns: Client, Drafts, To review (the count, then a level tag with the worst flag), Figure slots, Created, State, and the arrow. State tag: Writing, No drafts, Review required (always neutral gray; the level tag beside the count carries the severity) or Drafted.
4. **Client page** (open a client from the list or the sidebar):
   - ghost button "All clients" (back) on top;
   - big avatar (52 px), code, "Created {date}";
   - **bulk download** "Download all 3 (.docx)" at the right of the header: one click saves **three separate .docx files** ({code}_CE1.docx, {code}_CE2.docx, {code}_CE3.docx). **No zip.** The button then shows a check and "Saved 3 files" for 3 seconds, and the page shows "Downloaded {time}". Chrome may ask once "Allow this site to download multiple files?". The person must allow it;
   - **a flat stat strip, no cards** (changed 2026-12-17): four counts in one row between two hairlines with hairline dividers: drafts written (green icon), sections to review (rose), blanks to fill (lime), figure slots open (sky). Each has a bare 22 px icon, the number in Schibsted Grotesk 26 px and a 13 px ink2 label. No fill, no radius;
   - **tabs**: CE 1, CE 2, CE 3 and "Activity (n)". Each CE tab starts with "Download CE n (.docx)" then the draft page. Activity lists up to 8 events with an icon tile, text and time.

## 11. Motion

Motion shows a state change. It is never decoration.

- Ease: `cubic-bezier(.16, 1, .3, 1)`.
- Hover and colour changes: 140 ms. Background fills 160 to 260 ms. Step line colour 300 ms.
- Bar width grows over 700 ms. Moving stripes (1 s, linear, loop) and the spinner (1 s, linear, loop) run **only while work is running**.
- Step check "pop": 380 ms. "Downloaded" text "settle" (rises 4 px, fades in): 400 ms.
- Button press: 1 px down, scale .985.
- `prefers-reduced-motion: reduce` turns every animation and transition off. Keep it that way for any new motion.

## 12. Accessibility

- Text contrast 4.5:1 or better (the only text pair below is the disabled primary button, which is exempt). Icons 3:1, with the known gaps in 14.
- **Focus is always visible.** Buttons, tabs, the sidebar view radio and the bulk download button show a 2 px ring drawn inside their edge (no outline outside, see 6). Inputs and textareas keep a 3 px navy outline 2 px outside, with a navy border and soft halo. Never remove it.
- Progress is `role="progressbar"` with `aria-label="Progress"`, `aria-valuemin="0"`, `aria-valuemax="100"` and `aria-valuenow`.
- Errors use `role="alert"`. Other messages use `role="status"`.
- Icons and avatars are `aria-hidden`. The words beside them carry the meaning.
- Everything works with the keyboard: Tab order follows the page, Enter and Space press buttons. The bulk download is a real `<button>`.
- Desktop first. At 900 px or less: smaller page padding, the stat strip in 2 columns with a hairline between the rows, the draft page padding shrinks, number badges move above the text.
- Plain English at a low reading level for a team that reads English as a second language.

## 13. Do and don't

Do:
- Use the tint for fills and the dark value for text on it.
- Put an icon and words on every state.
- Keep one primary button per view.
- Keep numbers in Schibsted Grotesk and draft text in Literata.
- Show how serious a flag is with a level tag and the three existing tones, not with a new colour.
- Use the client code in every place. Show the next step in every empty state.

Don't:
- Use an emoji, a coloured dot as a status, or an icon without words.
- Use violet, pink or teal to mean a state.
- Put the AI vendor, model or token counts on a working screen.
- Make or fake a figure. A figure slot points to the client's own file.
- Add a zip download or a second primary button.
- Add motion that does not show a state change.
- Write copy that sounds like marketing.

## 14. Known gaps and choices (2026-12-17)

Run panels, no-match and invalid-code messages were reworked on 2026-12-17 (see 9). Fixed on 2026-12-17: low text contrast on phase labels and paragraph numbers, two greens, Stopped drawn in two colours, a 2 px focus ring in the sidebar and in the bulk button (the focus ring is now drawn inside the button), an unused sky tag, tags that vanished on a panel of the same tint (now a white pill), small text sizes (hint, saved files, reasons, paragraph number, column header), figure frames indented twice, the markdown font, nine unused icons.

Left as they are, on purpose:
1. The field border (line2 #D5D9E1) is 1.41:1 on white. Hover and focus use darker colours.
2. Orange, gray and teal strong icons on their own tints are below 3:1 (2.53, 2.71, 2.79). Lime, which replaced amber, passes (3.66). They always sit next to a text label.
3. Step-header tags are plain text, except Done which has a check. By design.
4. The disabled primary button text is 4.36:1. Disabled controls are exempt.
5. Step circles use the identity hues (brand, sky, violet, pink) and section icons rotate through five hues. The Up next tag is always brand.

Note: the text inside a figure frame (the slot description and the placed file name) inherits the draft font, Literata, because the frame sits inside the paragraph. The "Figure n" label is Albert Sans.

## 15. Where things live

| What | Where |
|---|---|
| This rulebook | `docs/BRAND.md` |
| Visual sheet (double click to open) | `docs/brand-sheet.html` |
| Voice rules, product principles | `PRODUCT.md` |
| Design brief | [`DESIGN.md`](../DESIGN.md) (repo root) |
| Colour families (`HUES`), CSS, logo (`MARK`), fonts | `ui_next/style.py` |
| Icons (Lucide inner markup) | `ui_next/icons.py` |
| Screens, states, exact copy, level tags | `ui_next/app.py` |
| Backend calls for the UI | `ui_next/data.py` |
| Bulk download button (3 separate .docx) | `ui_next/bulk.py` |
| Fonts (4 woff2 files) | `ui_next/static/fonts/` |
| Favicon | `ui_next/static/favicon.png` |
| Streamlit theme (navy primary, white page, soft sidebar) | `ui_next/.streamlit/config.toml` |
| UI tests | `ui_next/tests/` |
| Old UI (Phase 1, still the one `run.bat` starts) | `ui/` |
