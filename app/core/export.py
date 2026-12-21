"""Word export and review pack for Career Episodes. Local only, no network, no LLM."""
import csv
import io
import json
import re
import zipfile

from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from docx.image.image import Image
from docx.shared import Inches, Pt

from . import db, facts, figures, projects, rules, templates, verify
from . import draft
from .draft import DRAFT_NOTE, LEVELS, review_flags, sections_reviewed

CE_NOS = (1, 2, 3)
GATE_NAMES = {"G1": "Documents checked", "G2": "Own projects checked",
              "G3": "Work based project matches the letter", "G4": "Final check"}
MARK = re.compile(r"(\[(?:FIGURE|MISSING)\b[^\]]*\])")
CTL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")  # a Word file cannot hold these (python-docx refuses them); drop, never crash
SOURCE_COLS = ["type", "title", "authors", "year", "doi", "url", "local_path", "verified", "verified_by", "used_in"]


def ce_sections(case_id, ce_no):
    """{section_key: text} for one CE, in template order."""
    return {s["key"]: (db.kv_get(case_id, f"section:{ce_no}:{s['key']}") or {}).get("text", "").strip()
            for s in templates.SECTIONS}


def case_sources(case_id):
    with db.conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM sources WHERE case_id=? ORDER BY id", (case_id,))]


def check_all(case_id):
    """({ce_no: findings} for CEs that have any text, whole-case findings)."""
    secs = {n: ce_sections(case_id, n) for n in CE_NOS}
    secs = {n: s for n, s in secs.items() if any(s.values())}
    per_ce = {n: rules.check_ce(s) for n, s in secs.items()}
    return per_ce, rules.check_case(list(secs.values()), bool(db.list_files(case_id, "letter")))


def gate_status(case_id):
    """The four optional team lead ticks: [{gate, name, signed, text, note}]. Never blocks anything."""
    return [{"gate": g, "name": GATE_NAMES[g], "signed": bool(v),
             "text": f"Signed by {v['by']} on {str(v['at'])[:10]}" if v else "Not ticked", "note": (v or {}).get("note") or ""}
            for g, v in db.gates(case_id).items()]


def _reference(s):
    head = " ".join(x for x in (s.get("authors"), f"({s['year']})" if s.get("year") else "") if x)
    doi = s.get("doi") or ""
    link = (doi if doi.startswith("http") else f"https://doi.org/{doi}") if doi else s.get("url") or ""
    text = ". ".join(p.rstrip(".") for p in (head, s.get("title"), link) if p)
    return CTL.sub("", text) + ("" if s.get("verified") else " (unverified)")


def _add_text(par, text):
    for part in MARK.split(CTL.sub("", text)):
        if part:
            run = par.add_run(part)
            if MARK.fullmatch(part):  # the whole marker, alt text included, stays visible and yellow
                run.font.highlight_color = WD_COLOR_INDEX.YELLOW


def out_dir(case_id):
    d = db.case_dir(case_id) / "output"
    d.mkdir(exist_ok=True)
    return d


def _add_figure(doc, lead, k, info, pic):
    """The client's own picture, then its caption with the source file name. lead = "n. " or "" (number already written)."""
    img = Image.from_blob(pic[0])
    doc.add_picture(io.BytesIO(pic[0]), width=min(Inches(5.5), Inches(8) * img.px_width // img.px_height))
    doc.add_paragraph(CTL.sub("", f"{lead}Figure {k}: {info['alt']} (Source: {info['file']})"))


def _add_paragraph(doc, n, p, placed):
    """Numbered paragraph n. A figure slot with a placed client picture becomes the picture and its caption; every
    other part of the paragraph (a [MISSING: ...] line, an open slot, text) stays visible. The number is written once."""
    lead, pos = f"{n}. ", 0

    def text(t):
        nonlocal lead
        if t.strip():
            _add_text(doc.add_paragraph(), lead + t.strip())
            lead = ""

    for m in rules._FIGURE.finditer(p):
        info = placed.get(int(m.group(1)))
        pic = figures.picture(info) if info else None
        if pic:
            text(p[pos:m.start()])
            _add_figure(doc, lead, int(m.group(1)), info, pic)
            lead, pos = "", m.end()
    text(p[pos:])


def reviewed_blockers(case_id, ce_no):
    """The reviewed working copy needs confirmation for each included section."""
    secs = ce_sections(case_id, ce_no)
    if not any(secs.values()):
        return [f"Career Episode {ce_no} has no draft yet."]
    ticked = sections_reviewed(case_id, ce_no)
    todo = [s["label"] for s in templates.SECTIONS if (secs[s["key"]].strip() or s["key"] not in templates.OPTIONAL)
            and not (secs[s["key"]].strip() and s["key"] in ticked)]
    return [f"The applicant has not ticked: {', '.join(todo)}."] if todo else []


def _final_figures(secs, placed):
    """Remove standalone optional slots only when they are unavailable and unreferenced. Renumber the rest in order."""
    blockers, order = [], []
    referenced = {int(n) for t in secs.values() for n in verify._REF.findall(rules._FIGURE.sub("", t))}
    out = {}
    for key, text in secs.items():
        def slot(m):
            n = int(m[1])
            if n in order:
                blockers.append(f"Figure {n} occurs more than once.")
            if n not in placed or not figures.picture(placed[n]):
                standalone = not (text[text.rfind('\n', 0, m.start()) + 1:m.start()].strip()
                                  or text[m.end():].split('\n', 1)[0].strip())
                if standalone and n not in referenced and re.match(r"\s*optional\b", m[2], re.I):
                    return ""
                blockers.append(f"Figure {n} has no available image.")
            order.append(n)
            return m[0]
        out[key] = rules._FIGURE.sub(slot, text)
    mapping = {old: i for i, old in enumerate(order, 1)}
    if blockers:
        return out, placed, list(dict.fromkeys(blockers))
    token = re.compile(r"(\[FIGURE\s+|\bFig(?:ure)?s?\.?\s*)(\d+)", re.I)
    out = {k: token.sub(lambda m: m[1] + str(mapping.get(int(m[2]), int(m[2]))), text) for k, text in out.items()}
    return out, {mapping[n]: placed[n] for n in order}, []


def clean_blockers(case_id, ce_no):
    secs = ce_sections(case_id, ce_no)
    blockers = reviewed_blockers(case_id, ce_no)
    if not any(secs.values()):
        return blockers
    f = facts.get_facts(case_id, ce_no)
    if not (f["attested_by"] and f["attested_at"]):
        blockers.append("The applicant's own-work confirmation is missing.")
    ticks = sections_reviewed(case_id, ce_no)
    if ticks and (any(not t.get("basis") or not t.get("by") or not t.get("at") for t in ticks.values())
                  or len({t.get("by", "").casefold() for t in ticks.values()}) > 1):
        blockers.append("Confirm the included sections again under the applicant's name.")
    blanks = [s["label"] for s in templates.SECTIONS if re.search(r"\[MISSING\b", secs[s["key"]], re.I)]
    if blanks:
        blockers.append("Resolve missing information in " + ", ".join(blanks) + ".")
    if any(re.search(r"\bREVIEW REQUIRED\b", t, re.I) or CTL.search(t) for t in secs.values()):
        blockers.append("Remove internal review instructions or invalid text from the sections.")
    if any(re.search(r"\[FIGURE\b", rules._FIGURE.sub("", t), re.I) for t in secs.values()):
        blockers.append("Correct malformed figure slots in the draft.")
    _, _, figures_errors = _final_figures(secs, figures.placements(case_id, ce_no))
    blockers.extend(figures_errors)
    project = projects.for_ce(case_id, ce_no)
    findings = (draft._claim_findings(case_id, f, project, secs) if project else
                verify.calc_findings(secs) + verify.figure_findings(secs))
    blockers.extend(dict.fromkeys(x["message"] for x in findings))
    return blockers


def _review_record(case_id, ce_no, secs, placed):
    """One line for the clean file: who confirmed it and when, and what is still open (blanks stay visible and yellow)."""
    ticks = sections_reviewed(case_id, ce_no).values()
    text = (f"Read and confirmed section by section by the applicant ({', '.join(sorted({t['by'] for t in ticks}))}), "
            f"last on {max(t['at'] for t in ticks)[:10]}.")
    blanks = sum(len(re.findall(r"\[MISSING\b", t, re.I)) for t in secs.values())
    slots = sum(int(m.group(1)) not in placed or not figures.picture(placed[int(m.group(1))])
                for t in secs.values() for m in rules._FIGURE.finditer(t))
    return text + (f" Still open (yellow below): {blanks} blank(s), {slots} figure slot(s)." if blanks or slots else "")


def finalise(case_id, ce_no):
    if why := clean_blockers(case_id, ce_no):
        raise ValueError(" ".join(why))
    db.kv_set(case_id, f"finalised:{ce_no}", {k: draft._review_hash(v) for k, v in ce_sections(case_id, ce_no).items()
                                           if v.strip()})


def export_ce(case_id, ce_no, clean=False, reviewed=False, finalise_copy=True):
    """Write a marked draft, a reviewed working copy, or a validated final clean document."""
    if (why := clean_blockers(case_id, ce_no) if clean else reviewed_blockers(case_id, ce_no) if reviewed else []):
        raise ValueError(" ".join(why))
    secs = ce_sections(case_id, ce_no)
    placed = figures.placements(case_id, ce_no)
    if clean:
        secs, placed, errors = _final_figures(secs, placed)
        if errors:
            raise ValueError(" ".join(errors))
    numbered = rules.number_paragraphs(secs)
    doc = Document()
    if not clean:
        note = doc.add_paragraph().add_run(DRAFT_NOTE)
        note.italic, note.font.size = True, Pt(9)
    flags = {} if clean or reviewed else review_flags(case_id, ce_no)
    doc.add_heading(f"Career Episode {ce_no}", 0)
    if reviewed and not clean:
        doc.add_paragraph(_review_record(case_id, ce_no, secs, placed))
    elif not clean:
        count = [sum(f["level"] == lv for v in flags.values() for f in v) for lv in LEVELS]
        doc.add_paragraph("Review summary: " + ", ".join(f"{c} {lv}" for c, lv in zip(count, LEVELS)) + ".")
    for s in templates.SECTIONS:
        if s["key"] in templates.OPTIONAL and not secs[s["key"]].strip():
            continue
        if s["key"] in flags:  # above the heading, yellow like the figure slots
            doc.add_paragraph().add_run(CTL.sub("", "REVIEW REQUIRED: " + "; ".join(  # a reason can quote section text
                f"{f['level'].upper()}: {f['reason']}" for f in flags[s["key"]]))).font.highlight_color = \
                WD_COLOR_INDEX.YELLOW
        doc.add_heading(s["label"], 1)
        paras = [(n, p) for n, key, p in numbered if key == s["key"]]
        for n, p in paras:
            _add_paragraph(doc, n, p, placed)  # the client's own picture goes where its slot was
        if not paras:
            _add_text(doc.add_paragraph(), f"[MISSING: {s['label']} text]")
    refs = sorted((r for r in case_sources(case_id)
                   if any(u.get("ce") == ce_no for u in json.loads(r["used_in"] or "[]"))),
                  key=lambda r: ((r.get("authors") or "").lower(), (r.get("title") or "").lower()))
    if refs:
        doc.add_heading("References", 1)
        for r in refs:
            doc.add_paragraph(_reference(r))
    suffix = "_clean" if clean else "_reviewed" if reviewed else ""
    path = out_dir(case_id) / f"CE{ce_no}{suffix}.docx"
    doc.save(path)
    if clean and finalise_copy:
        finalise(case_id, ce_no)
    return path


def export_all(case_id):
    """Zip of CE 1..3 .docx files (only CEs that have text) at data/cases/<case>/output/career_episodes.zip.
    Raises ValueError when no CE has any text."""
    nos = [n for n in CE_NOS if any(ce_sections(case_id, n).values())]
    if not nos:
        raise ValueError("No Career Episode has any text yet.")
    files = [export_ce(case_id, n) for n in nos]
    path = out_dir(case_id) / "career_episodes.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.name)
    return path


def _write_sources(case_id, path):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, SOURCE_COLS, extrasaction="ignore")
        w.writeheader()
        for r in case_sources(case_id):
            w.writerow({**r, "verified": "yes" if r["verified"] else "no"})


def _yn(v):
    return "unchecked" if v is None else "yes" if v else "NO"


def _profile_md(case_id):
    p = db.kv_get(case_id, "profile")
    if not p:
        return "# Profile summary\n\nNo profile saved.\n"
    cv = p.get("cv") or {}
    lines = ["# Profile summary", "", f"Confirmed by reviewer: {'yes' if p.get('confirmed') else 'no'}", "", "## Education"]
    lines += [f"- {e.get('university', '')}: {e.get('level', '')} {e.get('program', '')} "
              f"({e.get('start_year', '')}-{e.get('end_year', '')})" for e in p.get("education") or []] or ["- None recorded."]
    lines += ["", "## Employment"]
    lines += [f"- {e.get('employer', '')}: {e.get('title', '')} ({e.get('start', '')} to {e.get('end', '')})"
              for e in cv.get("employment") or []] or ["- None recorded."]
    lines += ["", "## Letters checklist"]
    for le in p.get("letters") or []:
        lines.append(f"- {le.get('type', '')} letter, {le.get('employer', '')}, {le.get('start', '')} to {le.get('end', '')}, "
                     f"{le.get('job_title', '')}, {le.get('duties_count', 0)} duties")
        lines.append("  " + ", ".join(f"{k}: {_yn(v)}" for k, v in (le.get("checklist") or {}).items()))
    if not p.get("letters"):
        lines.append("- None recorded.")
    return "\n".join(lines) + "\n"


def _finding(f):
    return f"- {f.severity.upper()} {f.rule_id}{f' ({f.section})' if f.section else ''}: {f.message}"


def _report_md(case_id, per_ce, case_findings):
    lines = ["# Checks report", "", "## Team lead review (optional ticks)", ""]
    lines += [f"- {g['name']}: {g['text']}" + (f" ({g['note']})" if g["note"] else "") for g in gate_status(case_id)]
    for n, findings in per_ce.items():
        lines += ["", f"## Career Episode {n}", ""] + ([_finding(f) for f in findings] or ["No findings."])
    lines += ["", "## Whole case", ""] + ([_finding(f) for f in case_findings] or ["No findings."])
    srcs = case_sources(case_id)
    lines += ["", "## Sources", "",
              f"{len(srcs)} sources, {sum(1 for s in srcs if not s['verified'])} unverified.", "", "## LLM usage", ""]
    use = db.usage_summary(case_id)
    if use:
        lines += ["| Step | Model | Calls | Tokens in | Tokens out |", "|---|---|---|---|---|"]
        lines += [f"| {u['step']} | {u['model']} | {u['calls']} | {u['in_t']} | {u['out_t']} |" for u in use]
    else:
        lines.append("No LLM calls recorded.")
    return "\n".join(lines) + "\n"


def export_pack(case_id, force_reason=None):
    """Write CE docx files, sources.csv, profile_summary.md, checks_report.md and pack.zip. Returns the folder.
    Never blocked: the four team lead ticks are optional and only listed in the report. force_reason is accepted
    for older callers and not used."""
    per_ce, case_findings = check_all(case_id)
    out = out_dir(case_id)
    files = [export_ce(case_id, n) for n in per_ce]
    for name, text in (("profile_summary.md", _profile_md(case_id)),
                       ("checks_report.md", _report_md(case_id, per_ce, case_findings))):
        (out / name).write_text(text, encoding="utf-8")
        files.append(out / name)
    _write_sources(case_id, out / "sources.csv")
    files.append(out / "sources.csv")
    with zipfile.ZipFile(out / "pack.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.name)
    return out
