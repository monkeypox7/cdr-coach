"""The only place the Phase 1 UI touches the backend (app/core). Read-only use of core, no UI code here."""
import hashlib
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from core import db, draft, export, extract, facts, outline, pipeline, projects, rules, templates  # noqa: E402

UPLOAD_TYPES = extract.UPLOAD_TYPES  # the file types the upload boxes accept

CES = (1, 2, 3)
FIGURE = re.compile(r"\[FIGURE\s*(\d+)\s*:\s*([^\]]*)\]", re.I)
NOTE = draft.DRAFT_NOTE


class NotReady(RuntimeError):
    """The backend cannot do this yet; the message is safe to show."""


def start():
    if os.environ.get("CE_DATA"):  # manual tests: use a throw-away data folder instead of data/
        db.DATA = Path(os.environ["CE_DATA"])
        db.DB_PATH = db.DATA / "app.db"
    db.init_db()


def normalize(code):
    """'ps 0011' -> 'PS-0011'. ValueError (plain message) when it is not a client code."""
    return db.normalize_code(code)


def by_code(code):
    return db.get_case_by_code(code)


def overview(query=""):
    """One row per client whose code contains the text, newest first: how many reports it has and what needs review."""
    out = []
    for c in db.find_cases(query):
        ces = load(c["id"])
        out.append({"id": c["id"], "code": c["code"], "created": (c.get("created_at") or "")[:10], "drafts": len(ces),
                    "review": sum(s["review"] for x in ces for s in x["sections"]),
                    "figures": sum(len(s["figures"]) for x in ces for s in x["sections"])})
    return out


def new_case(code):
    """A client is saved under a code like PS-0011. ValueError (plain message) for anything else."""
    return db.create_case(code.strip())


def files(case_id):
    return {slot: [f["filename"] for f in db.list_files(case_id, slot)] for slot in db.SLOTS}


def save_uploads(case_id, uploads):
    """uploads = {slot: [UploadedFile]}. Adds only files whose name is not saved yet in that slot."""
    for slot, items in uploads.items():
        have = {f["filename"] for f in db.list_files(case_id, slot)}
        for u in items:
            if re.sub(r"[^A-Za-z0-9._ -]", "_", u.name) not in have:
                db.add_file(case_id, slot, u.name, u.getvalue(), u.type)


def generate(case_id, details, attested_by, on_progress=None):
    """Documents + details -> 3 drafts. -> {ce_no: {"ok": bool, "skipped"/"error": message}}."""
    run = getattr(pipeline, "generate_all", None)
    if run is None:
        raise NotReady("The draft generator is not connected yet. Try again after the backend update.")
    return run(case_id, details=details, attested_by=attested_by, on_progress=on_progress)  # saves non-empty details


# Stages shown while the drafts are written. A stage is matched from the backend's own progress words, so a changed
# label never breaks the run, the card just stays on the last stage it understood.
STEPS = ("Read the documents", "Find the client's projects", "Choose the projects", "Collect the facts",
         "Write the drafts")
_WORDS = (("document",), ("project",), ("choos",), ("fact",), ("draft", "writ", "sav"))


def step_of(label):
    """Progress label -> index in STEPS (len(STEPS) = all done), or None when the label is not recognised."""
    low = str(label).lower()
    if low.startswith("done"):
        return len(STEPS)
    for i, words in enumerate(_WORDS):
        if any(w in low for w in words):
            return i
    return None


def coursework_only(case_id, nos):
    """Of these CE numbers, the ones whose project is only a subject on the transcript (the client has not described it)."""
    return [n for n in nos if (projects.for_ce(case_id, n) or {}).get("transcript_only")]


def outcome(result):
    """generate() result -> ([CE numbers written], [([CE numbers], reason)]) with equal reasons grouped."""
    written, groups = [], {}
    for n, r in result.items():
        if r.get("ok"):
            written.append(n)
        else:
            groups.setdefault(r.get("skipped") or r.get("error") or "This draft was not written.", []).append(n)
    return written, [(nos, why) for why, nos in groups.items()]


def load(case_id):
    """-> [{no, title, note, general, sections: [{key, label, paras: [(no, text)], figures: [(n, alt)], review, reasons}]}]
    Only episodes that have draft text. review = the applicant must check it before use."""
    out = []
    for n in CES:
        texts = {s["key"]: outline.load_text(case_id, n, s["key"]) for s in templates.SECTIONS}
        if not any(t.strip() for t in texts.values()):
            continue
        found = rules.check_ce(texts)
        flags = draft.review_flags(case_id, n)  # the same call the Word export uses
        nums = {}
        for no, key, par in rules.number_paragraphs(texts):
            nums.setdefault(key, []).append((no, par))
        secs = []
        for s in templates.SECTIONS:
            key, text = s["key"], texts[s["key"]]
            secs.append({"key": key, "label": s["label"], "paras": nums.get(key, []),
                         "figures": [(int(a), b.strip()) for a, b in FIGURE.findall(text)],
                         "review": key in flags, "reasons": [f["reason"] for f in flags.get(key, [])]})
        out.append({"no": n, "title": _title(case_id, n), "note": NOTE, "sections": secs,
                    "missing": facts.missing_fields(facts.get_facts(case_id, n)),
                    "general": [f.message for f in found if f.section is None and f.severity in ("error", "warn")][:4],
                    "stamp": hashlib.md5(("".join(texts.values()) + repr(db.kv_get(case_id, f"figures:{n}")) + repr(flags)).encode()).hexdigest()})
    return out


def _title(case_id, n):
    return (facts.get_facts(case_id, n)["fields"].get("title")
            or (projects.for_ce(case_id, n) or {}).get("title") or f"Career Episode {n}")


def docx_bytes(case_id, n):
    return export.export_ce(case_id, n).read_bytes()


def zip_bytes(case_id):
    return export.export_all(case_id).read_bytes()
