"""The client's own drafted CE reports: Word files in the 'draft' slot. Each one is the base of one Career Episode.
Its section text is saved as the CE's text, once per file, and recorded as the applicant's own (never replaced by a
new run). generate_all then writes only what is still empty. The words are the ones in the file, nothing is invented."""
import re

from docx import Document

from . import db, draft, outline, templates

_NAMES = {  # section key -> heading texts, letters only (so 'Nature of the Work:' and '3. nature of work' both match)
    "intro": ("introduction",), "background": ("background",), "objectives": ("objectives", "objective"),
    "nature_of_work": ("natureofwork", "natureofthework"),
    "org_chart": ("organizationalchart", "organisationalchart", "organizationalcharthierarchy",
                  "organizationalchartorhierarchy"),
    "duties": ("duties",), "pea": ("pea", "personalengineeringactivity", "personalengineeringactivitypea"),
    "problems": ("technicalproblemsandsolutions", "technicalproblems"), "creative": ("creativeworks", "creativework"),
    "team": ("teammanagement",), "codes": ("codesandethics", "codesandstandards", "codes"), "summary": ("summary",)}
_KEYS = [s["key"] for s in templates.SECTIONS]
_CE = re.compile(r"(?i)^career\s+episode\W*([123])\b")
_IN_NAME = re.compile(r"(?i)(?:ce|episode)\D{0,3}([123])")
_NUM = re.compile(r"^\d{1,3}[.)]\s+")
_CAPTION = re.compile(r"^Figure\s+(\d+):\s*(.*?)\s*\(Source:\s*(.*)\)$", re.S)
_NOTE = ("REVIEW REQUIRED", "Review summary", "Read and confirmed", "Draft written")  # this app's own lines in its export
MINE = draft._review_hash("the client's own drafted text")  # in drafted:<ce>, so a new run keeps the section as written


def parse(path):
    """-> (ce_no, {section key: text}). ce_no is 0 when the file has no 'Career Episode N' line. A heading only counts
    in template order, so a body line that repeats a heading word cannot jump back; text before the first heading is
    not a section."""
    ce, at, found = 0, -1, {}
    for par in Document(path).paragraphs:
        t = par.text.strip()
        if not t:
            continue
        if not ce and (m := _CE.match(t)):
            ce = int(m[1])
            continue
        head = re.sub(r"[^a-z]", "", t.lower())
        if head == "references":
            at = len(_KEYS)
        elif len(t) <= 70 and (nxt := next((i for i in range(at + 1, len(_KEYS)) if head in _NAMES[_KEYS[i]]), None)) is not None:
            at = nxt
        elif 0 <= at < len(_KEYS) and not t.startswith(_NOTE):
            t = _NUM.sub("", t)
            if m := _CAPTION.match(t):  # a picture's caption goes back to the slot it came from
                t = f"[FIGURE {m[1]}: {m[2]}. Source: {m[3]}]"
            found.setdefault(_KEYS[at], []).append(t)
    return ce, {k: "\n\n".join(v) for k, v in found.items()}


def import_drafts(case_id):
    """Save the sections of every not yet imported drafted CE report. -> {ce_no: file id} for all of them (the project
    of that file must become that CE). A file says its number in its first line ('Career Episode 2'), else in its name
    ('CE2'), else it takes the next free number in upload order. A finalised section is never replaced; each file is
    imported once, so later edits in the app are not overwritten by a second run."""
    read = []
    for f in db.list_files(case_id, "draft"):
        try:
            ce, secs = parse(f["path"]) if f["filename"].lower().endswith(".docx") else (0, {})
        except Exception:  # not a readable Word file: the normal reading of the documents reports it
            continue
        if secs:
            m = _IN_NAME.search(f["filename"])
            read.append([ce or (int(m[1]) if m else 0), f, secs])
    free = [n for n in (1, 2, 3) if n not in {r[0] for r in read}]
    pinned = {}
    for r in read:
        r[0] = r[0] if r[0] and r[0] not in pinned else (free.pop(0) if free else 0)
        if r[0]:
            pinned[r[0]] = r[1]["id"]
    for ce, f, secs in read:
        if not ce or pinned[ce] != f["id"] or db.kv_get(case_id, f"imported:{f['id']}"):
            continue
        locked = db.kv_get(case_id, f"finalised:{ce}") or {}
        saved = [k for k, text in secs.items() if k not in locked]
        for key in saved:
            outline.save_text(case_id, ce, key, secs[key])
        db.kv_set(case_id, f"drafted:{ce}", {**(db.kv_get(case_id, f"drafted:{ce}") or {}), **{k: MINE for k in saved}})
        db.kv_set(case_id, f"imported:{f['id']}", {"ce": ce, "sections": saved})
    return pinned
