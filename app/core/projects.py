"""Project candidates built only from the client's own material, and the "3 real projects" readiness check.

Stored in kv key "projects" (list, see docs/ARCHITECTURE.md). Never invents or sources projects: a candidate
without evidence is dropped, and a gap in the list is reported as a question for the client.
"""
import json
import mimetypes
import re
from pathlib import Path

from . import db, extract, llm

SOURCE_TYPES = ("own_file", "academic", "work")
MAX_FILE_CHARS = 6000
MAX_PDFS = 4  # scanned PDFs and images sent as file parts
TEXT_BUDGET = 48000  # characters of own file text in one prompt, shared by all files
# Labels the LLM puts on each candidate. rank_key() turns them into "easiest design project first".
KINDS = ("design", "build", "research", "other")  # design = design, calculation, modelling, drawing, analysis
SCOPES = ("small", "medium", "large")
_KIND_COST = {"design": 0, "other": 1, "build": 2, "research": 2}  # lower = easier for one design engineer
_SCOPE_COST = {"small": 0, "medium": 1, "large": 2}
TRANSCRIPT_GAP = "Client must give the real steps, numbers and results."

QUESTIONS_FOR_CLIENT = [
    "Ask the client: did you do coursework or semester projects, mainly in the last three semesters? "
    "Get the subject, what you built or tested, and any files.",
    "Ask the client: did you do lab work or experiments that you ran or analysed yourself? Get the lab reports.",
    "Ask the client: was there a final-year project? Get the title, supervisor, your own part and the report.",
    "Ask the client: did you do internship or job tasks with your own role? Get the tasks and a reference letter.",
]

SYSTEM = (
    "You list the REAL projects in a client's own material, for an Engineers Australia Career Episode. "
    "Use only the facts provided. Never invent a project. Never suggest projects from the internet, from other "
    "people or from examples. If a fact is missing, write it under gaps instead of guessing. If the material "
    "holds fewer than 3 real projects, return fewer than 3 and do not pad the list. Every project needs evidence: "
    "a short note saying where in the material it appears, plus the file_id when it comes from a listed file. "
    "Every file under OWN PROJECT FILES was uploaded by the client as their own work: give each file that shows a "
    "separate piece of work its own candidate (source_type own_file), even when the CV and letters are empty, and "
    "do not merge two different projects. Leave a file out only when it is clearly not the client's own project "
    "(a published paper or textbook by other authors, lecture notes, a blank form) and list it in skipped_files "
    "with a short reason. Label every candidate: kind = design (design, calculation, modelling, drawing or analysis), "
    "build (construction, fabrication, installation, site or hardware work), research (lab experiments or thesis "
    "research) or other; scope = small (one clearly bounded task that is simple to explain), medium, or large (many "
    "parts, long running, or a big team); solo = true when the client's own part could be done by one engineer "
    "alone with a computer and software, false when it needed a site, a lab, special hardware or a big team. List "
    "every real project even when it is large: the app ranks them. Only when fewer than 3 candidates are left, you "
    "may add coursework candidates taken ONLY from TRANSCRIPT SUBJECTS, preferring design-type subjects: set "
    "transcript_only true, put the exact subject name in subjects, and write no description, because nothing is "
    "known about what the client built. Never use a subject that is not in the list. A subject marked last3 is in "
    "the last three semesters of its transcript, which the app ranks first: prefer such design-type subjects for "
    "coursework candidates, but link a project to a subject only when it clearly relates, never to move it up."
)

SCHEMA = {
    "type": "object",
    "properties": {"candidates": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "source_type": {"type": "string", "enum": list(SOURCE_TYPES)},
            "description": {"type": "string"},
            "evidence": {"type": "array", "items": {
                "type": "object",
                "properties": {"file_id": {"type": "integer"}, "note": {"type": "string"}},
                "required": ["note"]}},
            "subjects": {"type": "array", "items": {"type": "string"}},
            "gaps": {"type": "array", "items": {"type": "string"}},
            "kind": {"type": "string", "enum": list(KINDS)},
            "scope": {"type": "string", "enum": list(SCOPES)},
            "solo": {"type": "boolean"},
            "transcript_only": {"type": "boolean"},
        },
        "required": ["title", "source_type", "evidence"]}},
        "skipped_files": {"type": "array", "items": {
            "type": "object",
            "properties": {"file_id": {"type": "integer"}, "reason": {"type": "string"}},
            "required": ["file_id", "reason"]}}},
    "required": ["candidates"],
}


def load(case_id):
    return db.kv_get(case_id, "projects", []) or []


def for_ce(case_id, ce_no):
    return next((p for p in load(case_id) if p.get("selected") and p.get("ce_no") == ce_no), None)


def _norm(title):
    return re.sub(r"[^a-z0-9]+", " ", str(title).lower()).strip()


def _semester(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def education_subjects(profile):
    """Flat [{name, semester}] from profile.education (defensive: the profile may be partial). A subject in the last
    three semesters of its own transcript also gets "last3": True. The end of a transcript is its total_semesters
    when known (or the highest semester listed, if that is higher), so 8 semesters give 6, 7, 8 and 10 give 8, 9, 10."""
    out = []
    for ed in (profile or {}).get("education") or []:
        subs = [(str(s.get("name") or "").strip(), _semester(s.get("semester"))) for s in ed.get("subjects") or []]
        end = max([_semester(ed.get("total_semesters"))] + [sem for _, sem in subs])
        for name, sem in subs:
            if name:
                out.append({"name": name, "semester": sem, **({"last3": True} if end - 2 <= sem <= end and sem > 0
                                                              else {})})
    return out


def _map_subjects(names, edu):
    """Match subject names to the transcript. Names not on the transcript are dropped."""
    out = []
    for raw in names or []:
        n = str(raw).strip().lower()
        if not n:
            continue
        hit = next((s for s in edu if s["name"].lower() == n), None) or next(
            (s for s in edu if n in s["name"].lower() or s["name"].lower() in n), None)
        if hit and hit["name"] not in [o["name"] for o in out]:
            out.append(dict(hit))
    return out


def _candidate(title, source_type, description, evidence, subjects, gaps, manual=False, labels=None):
    gaps = [g for g in (str(x).strip() for x in gaps or []) if g]
    if not subjects:
        gaps.append("No transcript subject linked yet.")
    return {"id": "", "title": title, "source_type": source_type, "description": description,
            "evidence": evidence, "subjects": subjects, "gaps": gaps, "selected": False, "ce_no": None,
            "manual": manual, **(labels or {})}


def _labels(c):
    """The ranking labels of one LLM candidate; anything outside the allowed values is left out (= neutral)."""
    out = {k: c[k] for k, allowed in (("kind", KINDS), ("scope", SCOPES)) if c.get(k) in allowed}
    if isinstance(c.get("solo"), bool):
        out["solo"] = c["solo"]
    return out


def _coursework(c, edu):
    """A candidate that rests only on a transcript subject. Built from the transcript entry alone: the title, the
    evidence and the gap are ours, never the model's words, so nothing about what the client built can be invented.
    None when the subject is not on the client's transcript."""
    subs = _map_subjects(c.get("subjects"), edu)[:1]
    if not subs:
        return None
    s = subs[0]
    note = f"Transcript entry: {s['name']}" + (f", semester {s['semester']}" if s["semester"] else "")
    return _candidate(f"{s['name']} (coursework)", "academic", "", [{"file_id": None, "note": note}], subs,
                      [TRANSCRIPT_GAP], labels={**_labels(c), "transcript_only": True})


def rank_key(p):
    """Sort key, best first: candidates with real project material before bare transcript subjects; then those linked
    to a subject in the last 3 semesters of the transcript (a subject's "last3" mark, see education_subjects) before
    the rest; then small, well-bounded design work one engineer can do alone before large, build, lab or team work (a
    missing label counts as the middle); then the higher transcript semester. Pure: reads only the candidate."""
    cost = (_KIND_COST.get(p.get("kind"), 1) + _SCOPE_COST.get(p.get("scope"), 1)
            + (2 if p.get("solo") is False else 0))
    subs = p.get("subjects") or []
    return (bool(p.get("transcript_only")), not any(s.get("last3") for s in subs), cost,
            -max([s["semester"] for s in subs] or [0]))


def pick_three(plist):
    """The 3 best real candidates (with evidence) for CE 1..3. Fewer than 3 real ones give fewer; nothing is added."""
    return sorted((p for p in plist if p.get("evidence")), key=rank_key)[:3]


def _clean(raw, edu, valid_ids):
    """Post-process LLM output: drop candidates with no evidence, bad type, or only invented file ids. Coursework
    candidates are rebuilt from the transcript and kept only to fill up to 3."""
    out, seen, coursework = [], set(), []
    for c in raw or []:
        if c.get("transcript_only"):
            cw = _coursework(c, edu)
            if cw and _norm(cw["title"]) not in seen:
                seen.add(_norm(cw["title"]))
                coursework.append(cw)
            continue
        title = str(c.get("title") or "").strip()
        if not title or _norm(title) in seen or c.get("source_type") not in SOURCE_TYPES:
            continue
        evidence = []
        for e in c.get("evidence") or []:
            fid = e.get("file_id") or None
            if fid is not None and fid not in valid_ids:
                continue
            note = str(e.get("note") or "").strip()
            if note or fid:
                evidence.append({"file_id": fid, "note": note})
        if not evidence:
            continue
        seen.add(_norm(title))
        out.append(_candidate(title, c["source_type"], str(c.get("description") or "").strip(), evidence,
                              _map_subjects(c.get("subjects"), edu), c.get("gaps"), labels=_labels(c)))
    return out + sorted(coursework, key=rank_key)[:max(0, 3 - len(out))]


def _finish(plist):
    """Give new candidates an id, then sort best first (see rank_key)."""
    used = {p["id"] for p in plist if p["id"]}
    n = 0
    for p in plist:
        if not p["id"]:
            n += 1
            while f"p{n}" in used:
                n += 1
            p["id"] = f"p{n}"
            used.add(p["id"])
    return sorted(plist, key=rank_key)


def _read_file(f, cap=MAX_FILE_CHARS):
    """(text, attach) for one own project file. Files with a text layer give their text (first `cap` characters), which
    is much smaller than the file. Scanned PDFs and images give (bytes, mime) to send as a file part. Unreadable or
    unsupported files give ('', None)."""
    p = Path(f["path"])
    ext = p.suffix.lower()
    try:
        if ext in extract.IMAGE_TYPES:
            return "", (p.read_bytes(), mimetypes.guess_type(str(p))[0] or "image/png")
        if ext == ".pdf" or ext in extract.TEXT_TYPES:
            doc = extract.file_text(p)
            if doc["scanned"]:
                return "", (p.read_bytes(), "application/pdf")
            return doc["text"].strip()[:cap], None
    except Exception:  # unreadable file: the candidate list simply lacks it
        pass
    return "", None


def text_cap(n_files, budget=TEXT_BUDGET, lo=3000, hi=12000):
    """Characters of text allowed per file when n_files share one prompt."""
    return min(hi, max(lo, budget // max(1, n_files)))


def unread_files(case_id):
    """File names of the own project files the app could not read (unsupported type, or no text and no picture)."""
    return [f["filename"] for f in db.list_files(case_id, "project") if _read_file(f) == ("", None)]


def _mock(mentioned, files, edu):
    """Offline answer built from the same material the prompt gets. Adds nothing the client did not supply."""
    out = []
    for m in mentioned:
        text = f"{m.get('title', '')} {m.get('description', '')}".lower()
        out.append({"title": m.get("title", ""), "source_type": "work" if m.get("context") == "work" else "academic",
                    "description": m.get("description", ""),
                    "evidence": [{"note": "Mentioned in the CV (offline mock answer)."}],
                    "subjects": [s["name"] for s in edu if s["name"].lower() in text], "gaps": []})
    for f in files:
        out.append({"title": Path(f["filename"]).stem, "source_type": "own_file", "description": "",
                    "evidence": [{"file_id": f["id"], "note": f"Own project file {f['filename']}."}],
                    "subjects": [], "gaps": ["Read the file and confirm the project title and the client's part."]})
    return {"candidates": out}


def find_candidates(case_id):
    """Ask the LLM (or the offline mock) for candidates from the client's material; keep hand-added and selected
    ones; return the saved, sorted list."""
    profile = db.kv_get(case_id, "profile", {}) or {}
    cv = profile.get("cv") or {}
    mentioned = cv.get("projects_mentioned") or []
    employment = [{"employer": e.get("employer"), "title": e.get("title"), "duties": e.get("duties")}
                  for e in cv.get("employment") or []]
    notes = (db.get_case(case_id) or {}).get("notes", "").strip()
    files = db.list_files(case_id, "project") + db.list_files(case_id, "draft")
    edu = education_subjects(profile)
    existing = load(case_id)

    cleaned, fp = [], None
    if mentioned or employment or files or notes:
        blocks, attached = [], []
        for f in files:
            text, attach = _read_file(f, text_cap(len(files)))
            if attach is not None:
                text = "(not read: too many scanned files)"
                if len(attached) < MAX_PDFS:
                    attached.append(attach)
                    text = "(attached as a file)"
            mine = " (the client's own drafted Career Episode: it describes one project)" if f["slot"] == "draft" else ""
            blocks.append(f"[file_id={f['id']}] {f['filename']}{mine}\n{text}")
        prompt = (
            "Candidate projects for 3 Career Episodes, from this client's material only.\n"
            "source_type: own_file = described in an uploaded own project file; academic = coursework, lab or "
            "final-year work at university; work = done in a job.\n"
            "subjects: copy names exactly from the transcript list; leave out any that do not clearly relate.\n\n"
            f"TRANSCRIPT SUBJECTS:\n{json.dumps(edu, ensure_ascii=True)}\n\n"
            f"CV PROJECTS MENTIONED:\n{json.dumps(mentioned, ensure_ascii=True)}\n\n"
            f"CV EMPLOYMENT AND DUTIES:\n{json.dumps(employment, ensure_ascii=True)}\n\n"
            f"OWN PROJECT FILES:\n{chr(10).join(blocks) or '(none)'}\n\n"
            f"NOTES FROM THE CLIENT:\n{notes or '(none)'}")
        fp = llm.fingerprint(llm.models(), SYSTEM, prompt, *(b for b, _ in attached))
        if existing and db.kv_get(case_id, "projects_fp") == fp:  # same material and prompt: keep the saved list
            return existing
        out = llm.call("projects", prompt, system=SYSTEM, schema=SCHEMA, files=attached, case_id=case_id,
                       mock=lambda: _mock(mentioned, files, edu))
        valid_ids = {f["id"] for f in db.list_files(case_id)}
        cleaned = _clean((out or {}).get("candidates"), edu, valid_ids)
        # Why an own file gave no candidate (the model's reason), so it can be answered without reading the file.
        db.kv_set(case_id, "projects_skipped", [
            {"file_id": s["file_id"], "reason": str(s.get("reason") or "").strip()}
            for s in (out or {}).get("skipped_files") or [] if s.get("file_id") in valid_ids])

    keep = [p for p in existing if p.get("manual") or p.get("selected")]
    taken = {_norm(p["title"]) for p in keep}
    plist = _finish(keep + [c for c in cleaned if _norm(c["title"]) not in taken])
    db.kv_set(case_id, "projects", plist)
    if fp:
        db.kv_set(case_id, "projects_fp", fp)
    return plist


def add_manual_candidate(case_id, title, description, evidence_note, source_type, file_id=None, subjects=None):
    """Add a project the client described. Needs an evidence note: what the client told us or which file."""
    title, note = (title or "").strip(), (evidence_note or "").strip()
    if not title:
        raise ValueError("Enter the project title.")
    if not note:
        raise ValueError("Evidence note is required: what the client told us, or which file shows this project.")
    if source_type not in SOURCE_TYPES:
        raise ValueError(f"Type must be one of {', '.join(SOURCE_TYPES)}.")
    if file_id is not None and file_id not in {f["id"] for f in db.list_files(case_id)}:
        raise ValueError("That file does not belong to this case.")
    plist = load(case_id)
    if any(_norm(p["title"]) == _norm(title) for p in plist):
        raise ValueError("A project with this title is already in the list.")
    subs = _map_subjects(subjects, education_subjects(db.kv_get(case_id, "profile", {})))
    cand = _candidate(title, source_type, (description or "").strip(), [{"file_id": file_id, "note": note}],
                      subs, [], manual=True)
    plist = _finish(plist + [cand])
    db.kv_set(case_id, "projects", plist)
    return cand


def remove_candidate(case_id, project_id):
    db.kv_set(case_id, "projects", [p for p in load(case_id) if p["id"] != project_id])


def assign(case_id, mapping):
    """mapping {ce_no: project_id or ''}. Selects those projects for CE 1..3 and clears all others."""
    plist = load(case_id)
    by_id = {p["id"]: p for p in plist}
    ids = [pid for pid in mapping.values() if pid]
    if len(set(ids)) != len(ids):
        raise ValueError("Each project can be used for one CE only.")
    for ce, pid in mapping.items():
        if ce not in (1, 2, 3):
            raise ValueError("CE number must be 1, 2 or 3.")
        if pid and pid not in by_id:
            raise ValueError(f"Unknown project {pid}.")
        if pid and not by_id[pid]["evidence"]:
            raise ValueError(f"'{by_id[pid]['title']}' has no evidence, so it cannot be selected.")
    for p in plist:
        p["selected"], p["ce_no"] = False, None
    for ce, pid in mapping.items():
        if pid:
            by_id[pid]["selected"], by_id[pid]["ce_no"] = True, ce
    db.kv_set(case_id, "projects", plist)


def readiness(projects):
    """(ready, messages). Ready only with exactly 3 selected projects, each with evidence, one per CE 1..3.
    Never fills a gap: it says how many real projects are missing and what to ask the client."""
    real = [p for p in projects if p.get("evidence")]
    chosen = [p for p in projects if p.get("selected")]
    msgs = []
    if len(real) < 3:
        need = 3 - len(real)
        msgs.append(f"Only {len(real)} real project(s) with evidence. {need} more real project(s) needed.")
        msgs += QUESTIONS_FOR_CLIENT
        msgs.append("Do not fill the gap with outside projects. Every CE must be the client's own work.")
    elif len(chosen) != 3:
        msgs.append(f"Select exactly 3 projects. Now {len(chosen)} selected.")
    elif [p for p in chosen if not p.get("evidence")]:
        msgs.append("Every selected project needs evidence.")
    elif sorted(p.get("ce_no") or 0 for p in chosen) != [1, 2, 3]:
        msgs.append("Give the 3 selected projects CE 1, CE 2 and CE 3, one each.")
    return not msgs, msgs
