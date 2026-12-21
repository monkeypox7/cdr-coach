"""The only place the Phase 1 UI touches the backend (app/core). No UI code here.
Also holds the draft run itself: it runs in a worker thread so the page can show live progress and a working Cancel."""
import functools
import hashlib
import io
import os
import re
import sys
import threading
import time
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from core import auth, completion, db, draft, export, extract, facts, facts_fill, figures, llm, outline, pipeline, projects, refs, rules, templates  # noqa: E402

UPLOAD_TYPES = extract.UPLOAD_TYPES  # the file types the upload boxes accept

CES = (1, 2, 3)
FIGURE = re.compile(r"\[FIGURE\s*(\d+)\s*:\s*([^\]]*)\]", re.I)
NOTE = draft.DRAFT_NOTE
LOG_KEY, LOG_MAX = "ui_log", 60  # the per-client revision table (what happened, when)
GENERIC = "The drafts could not be written. Please try again."


class NotReady(RuntimeError):
    """The backend cannot do this yet; the message is safe to show."""


class Cancelled(BaseException):
    """Raised inside the worker to stop between two steps. A BaseException so the backend's own
    'except Exception' blocks cannot swallow it."""


def start():
    if os.environ.get("CE_DATA"):  # manual tests: use a throw-away data folder instead of data/
        db.DATA = Path(os.environ["CE_DATA"])
        db.DB_PATH = db.DATA / "app.db"
    db.init_db()


# ---------- sign-in and the daily Gemini cap (the rules live in core/auth.py and core/llm.py) ----------

SignInError = auth.SignInError


def login_on():
    return auth.enabled()


def has_users():
    return bool(auth.list_users())


def sign_in(name, password):
    """-> the saved spelling of the name. SignInError (plain message) when the name or password is wrong or the name is locked."""
    return auth.sign_in(name, password)


def start_session(name):
    return auth.start_session(name)


def session_user(token):
    return auth.session_user(token)


def end_session(token):
    auth.end_session(token)


def spend_text():
    """'$1.20 of $5.00 today', or '' when nothing can be spent (no key, mock mode) or the cap is off."""
    return llm.budget_text()


def normalize(code):
    """'ps 0011' -> 'PS-0011'. ValueError (plain message) when it is not a client code."""
    return db.normalize_code(code)


def by_code(code):
    return db.get_case_by_code(code)


_OVERVIEW = {}  # case id -> (stamp, row): a client's list row is rebuilt only when something saved for it changed


def _stamp(case_id):
    """Changes whenever anything load() reads for this client changes (all of it is in the kv and files tables)."""
    with db.conn() as c:
        kv = c.execute("SELECT COUNT(*), MAX(updated_at), SUM(LENGTH(value)) FROM kv WHERE case_id=?", (case_id,)).fetchone()
        fl = c.execute("SELECT COUNT(*), MAX(id) FROM files WHERE case_id=?", (case_id,)).fetchone()
    return tuple(kv) + tuple(fl)


def overview(query=""):
    """One row per client whose code contains the text, newest first: how many reports it has and what needs review.
    Reading every draft of every client is slow, so a row is kept until the client's saved data changes (never while a run is active)."""
    out = []
    for c in db.find_cases(query):
        cid, running = c["id"], bool(job(c["id"]) and job(c["id"]).active)
        stamp = None if running else _stamp(cid)
        hit = _OVERVIEW.get(cid)
        if stamp is not None and hit and hit[0] == stamp:
            out.append({**hit[1], "created": (c.get("created_at") or "")[:10]})
            continue
        ces = load(cid)
        row = {"id": cid, "code": c["code"], "created": (c.get("created_at") or "")[:10], "drafts": len(ces),
               "review": sum(s["review"] for x in ces for s in x["sections"]),
               "top": top_level([s["level"] for x in ces for s in x["sections"]]),
               "figures": sum(len(s["figures"]) for x in ces for s in x["sections"])}
        if stamp is not None:
            _OVERVIEW[cid] = (stamp, row)
        out.append(row)
    return out


def recent(n=5):
    """The newest clients, codes only: [{id, code}]. Cheap, for the sidebar."""
    return [{"id": c["id"], "code": c["code"]} for c in db.find_cases("")[:n]]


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


def untracked(case_id):
    """How many sections of the three drafts have text this app has no record of writing (drafts from before records
    were kept). A new run keeps them unless the user says to replace them."""
    return sum(len(draft.untracked(case_id, n)) for n in CES)


def generate(case_id, details, attested_by, on_progress=None, replace_untracked=False):
    """Documents + details -> 3 drafts. -> {ce_no: {"ok": bool, "skipped"/"error": message}}."""
    run = getattr(pipeline, "generate_all", None)
    if run is None:
        raise NotReady("The draft generator is not connected yet. Try again after the backend update.")
    return run(case_id, details=details, attested_by=attested_by, on_progress=on_progress,  # adds non-empty details to the notes
               replace_untracked=replace_untracked)


# ---------- the draft run: one worker thread per client, polled by the page ----------

class Job:
    """One draft run. state: running -> done | failed | cancelling -> cancelled. Read by the page, written by the worker."""

    def __init__(self, cid, code):
        self.cid, self.code = cid, code
        self.state, self.label, self.frac = "running", "Starting", 0.0
        self.started, self.ended = time.time(), None
        self.result, self.error = {}, ""
        self.stop = threading.Event()

    @property
    def active(self):
        return self.state in ("running", "cancelling")

    def seconds(self):
        return int((self.ended or time.time()) - self.started)


JOBS = {}


def job(cid):
    return JOBS.get(cid)


def start_job(cid, code, details, attested_by, replace_untracked=False):
    """Start the run for this client and return at once. The page polls job(cid)."""
    old = JOBS.get(cid)
    if old and old.active:
        return old
    j = JOBS[cid] = Job(cid, code)

    def progress(label, frac=0.0, *_):
        if j.stop.is_set():
            raise Cancelled()
        j.label, j.frac = str(label), max(j.frac, min(1.0, float(frac or 0)))

    def work():
        state = "failed"
        try:
            j.result = generate(cid, details, attested_by, on_progress=progress, replace_untracked=replace_untracked)
            wrote = sum(1 for r in j.result.values() if r.get("ok"))
            state = "done" if wrote else "failed"
            j.error = "" if wrote else next((r.get("skipped") or r.get("error") for r in j.result.values() if not r.get("off")), GENERIC)
            log(cid, "generated" if wrote else "failed",
                f"{wrote} of 3 drafts written" if wrote else "No drafts written")
        except Cancelled:
            state = "cancelled"
            log(cid, "cancelled", "Stopped by the user")
        except (NotReady, ValueError) as ex:  # plain messages written for the user
            state, j.error = "failed", str(ex)
            log(cid, "failed", "Could not start")
        except Exception:  # details stay out of the page
            state, j.error = "failed", GENERIC
            log(cid, "failed", "Something went wrong")
        finally:
            j.ended = time.time()
            if state == "done":
                j.frac = 1.0
            j.state = state  # publish completion only after the result and history are saved

    threading.Thread(target=work, daemon=True, name=f"draft-{code}").start()
    return j


def cancel_job(cid):
    """Ask the run to stop. It stops at the next step; drafts already written stay."""
    j = JOBS.get(cid)
    if j and j.state == "running":
        j.state = "cancelling"
        j.stop.set()


# ---------- revision table: what happened to this client's drafts ----------

def log(case_id, kind, text, ce=0):
    rows = (db.kv_get(case_id, LOG_KEY, []) or [])[-(LOG_MAX - 1):]
    db.kv_set(case_id, LOG_KEY, rows + [{"t": db.now(), "k": kind, "text": text, "ce": ce}])


def history(case_id):
    """Oldest first. Revision letter A, B, C... = each successful or partial draft run."""
    rows, rev = db.kv_get(case_id, LOG_KEY, []) or [], 0
    out = []
    for r in rows:
        rev += r["k"] == "generated"
        out.append({**r, "rev": chr(64 + min(rev, 26)) if rev else "-"})
    return out


def downloaded_at(case_id, kind):
    """Time of the last download of this file (kind 'ce1', 'ce2', 'ce3', 'all') that is newer than the last draft run, else ''."""
    at = ""
    for r in history(case_id):
        if r["k"] == "generated":
            at = ""  # a new run makes every earlier download out of date
        elif r["k"] == "download" and r["text"] == kind:
            at = r["t"]
    return at


def coursework_only(case_id, nos):
    """Of these CE numbers, the ones whose project is only a subject on the transcript (the client has not described it)."""
    return [n for n in nos if (projects.for_ce(case_id, n) or {}).get("transcript_only")]


LEVELS = draft.LEVELS  # ("critical", "high", "low"), most serious first


def top_level(levels):
    """The most serious of these levels, or '' when there are none."""
    return next((l for l in LEVELS if l in levels), "")


def _flags(raw):
    """Backend flags -> [{level, reason}] in rank order (stable, so the backend's own order breaks ties).
    The backend gives {level, reason}; a plain reason text (older shape) counts as 'high'."""
    out = []
    for f in raw:
        f = f if isinstance(f, dict) else {"level": "high", "reason": f}
        out.append({"level": f["level"] if f.get("level") in LEVELS else "high", "reason": str(f.get("reason", ""))})
    return sorted(out, key=lambda f: LEVELS.index(f["level"]))


def _placed(case_id, ce_no):
    """{figure number: {"name": client file name, "uri": data: URI}} for the slots that got one of the client's own pictures.
    Reading pictures out of Word or PDF files takes a moment, so only the open client page asks for them (load(pictures=True))."""
    return figures.placed(case_id, ce_no)


def _web(url):
    """The link if it is plain http(s), else ''. javascript:, data: and file: links never reach the page."""
    url = str(url or "").strip()
    return url if re.fullmatch(r"https?://[^\s<>\"']+", url, re.I) else ""


def sources(case_id, ce_no):
    """What this episode was built from, for reference only (nothing here goes into the Word file or the draft text).
    -> {"files": [{name, supplied, path}], "refs": [{kind: paper|standard, text, section, visit, pdf}]}, papers first.
    files = refs.files_used(): the client's own files, each with what it supplied; a file is listed only if it is one of
    this client's saved files, so Download always works. refs = refs.references(): a paper's link is its DOI page, a standard's
    link is a web SEARCH (the page labels it that way); pdf is set only when the backend gave a link to an open-access PDF.
    A source list that cannot be read is simply empty: it never stops the drafts from being shown."""
    try:
        saved = {f["path"] for f in db.list_files(case_id)}
        files = [{"name": f["name"], "supplied": str(f.get("supplied") or "").strip(), "path": f["path"]}
                 for f in refs.files_used(case_id, ce_no) if f.get("path") in saved]
    except Exception:
        files = []
    try:
        found = []
        for r in refs.references(case_id, ce_no):
            text, visit = str(r.get("text") or "").strip(), _web(r.get("visit_url"))
            if text and visit:
                found.append({"kind": "standard" if r.get("kind") == "standard" else "paper", "text": text,
                              "section": str(r.get("section") or ""), "visit": visit, "pdf": _web(r.get("pdf_url"))})
    except Exception:
        found = []
    return {"files": files, "refs": found}


def reading(case_id, ce_no):
    """What was read to fill this episode's Fact Sheet, for the Sources tab: {summary, blank: [labels still empty after
    reading every file], unconfirmed: [labels the model gave but no file confirmed, so they were left out]}, or None
    when there is no reading yet. Never stops the page: an unreadable report is None."""
    try:
        r = facts_fill.read_report(case_id, ce_no)
        if not r:
            return None
        return {"summary": r["summary"], "unconfirmed": list(r.get("unconfirmed") or []),
                "blank": facts.missing_fields(facts.get_facts(case_id, ce_no))}
    except Exception:
        return None


def section_labels():
    """{section key: the label shown to the user}."""
    return {s["key"]: s["label"] for s in templates.SECTIONS}


def doc_checks(case_id):
    """What the document check found when the client's documents were read: [{level: error|warn, message}], errors first,
    otherwise in the backend's order. [] = checked and nothing to fix. None = the documents have not been read yet.
    A reading failure comes from the backend with its technical reason; only the plain part is kept."""
    p = db.kv_get(case_id, "profile")
    if not isinstance(p, dict) or "flags" not in p:
        return None
    out = []
    for f in p.get("flags") or []:
        f = f if isinstance(f, dict) else {"level": "warn", "message": f}
        msg = str(f.get("message") or "").strip()
        gone = re.fullmatch(r"(.+?): extraction failed \(.*\)", msg, re.S)
        if gone:
            msg = f"{gone.group(1)} could not be read. Check that the file opens, then generate again."
        if msg:
            out.append({"level": "error" if f.get("level") == "error" else "warn", "message": msg})
    return sorted(out, key=lambda f: f["level"] != "error")


def own_file(case_id, path):
    """The Path of one of this client's own saved files, or None: any other path is refused."""
    return next((Path(f["path"]) for f in db.list_files(case_id) if f["path"] == path), None)


def file_bytes(case_id, path):
    """The bytes of one of this client's own saved files (b"" if the path is not one of them)."""
    p = own_file(case_id, path)
    return p.read_bytes() if p else b""


PREVIEW_PDF_MAX = 25 * 1024 * 1024  # a bigger PDF is downloaded, not shown
PREVIEW_BLOCKS, PREVIEW_ROWS, PREVIEW_CHARS, PREVIEW_PAGES = 250, 40, 30000, 15  # how much of a Word, PDF or text file is shown


@functools.lru_cache(maxsize=8)  # reading a Word file takes a moment; the same bytes are never read twice
def _doc_blocks(blob):
    """A Word file as a flat, ordered list: ("h", text), ("p", text) or ("t", rows). (blocks, how many more were left out)."""
    doc, out = Document(io.BytesIO(blob)), []
    for el in doc.element.body.iterchildren():
        if el.tag == qn("w:p"):
            para = Paragraph(el, doc)
            if para.text.strip():
                out.append(("h" if (para.style.name or "").lower().startswith(("heading", "title")) else "p", para.text.strip()))
        elif el.tag == qn("w:tbl"):
            rows = [[c.text.strip() for c in r.cells] for r in Table(el, doc).rows[:PREVIEW_ROWS]]
            if any(c for r in rows for c in r):
                out.append(("t", rows))
    left, out = max(0, len(out) - PREVIEW_BLOCKS), out[:PREVIEW_BLOCKS]
    return tuple(out), left


@functools.lru_cache(maxsize=8)
def _pdf_blocks(blob):
    """A PDF as its text, page by page: ("h", "Page 1"), ("p", text) ... (blocks, how many pages were left out).
    Browsers refuse to show a PDF inside Streamlit's sandboxed frame, so the page shows the text, like a Word file."""
    pages = PdfReader(io.BytesIO(blob)).pages
    out = []
    for n, page in enumerate(pages[:PREVIEW_PAGES], 1):
        text = (page.extract_text() or "").strip()
        if text:
            out += [("h", f"Page {n}"), ("p", text)]
    return tuple(out), max(0, len(pages) - PREVIEW_PAGES)


def preview(case_id, path):
    """One of the client's own files, ready to read on the page (reading only: nothing is changed or written).
    -> {kind: image, bytes} | {kind: doc, blocks, more} (Word and PDF) | {kind: text, text, more} | {kind: none, why}.
    A file that cannot be read gives kind none with a plain reason, never an error."""
    p = own_file(case_id, path)
    try:
        if not p or not p.is_file():
            return {"kind": "none", "why": "This file is no longer saved."}
        ext = p.suffix.lower()
        if ext in (".jpg", ".jpeg", ".png"):
            return {"kind": "image", "bytes": p.read_bytes()}
        if ext == ".pdf":
            if p.stat().st_size > PREVIEW_PDF_MAX:
                return {"kind": "none", "why": "This PDF is too large to show here."}
            blocks, more = _pdf_blocks(p.read_bytes())
            return {"kind": "doc", "blocks": blocks, "more": more} if blocks else {"kind": "none", "why": "This PDF has no text to show (it may be a scan)."}
        if ext == ".docx":
            blocks, more = _doc_blocks(p.read_bytes())
            return {"kind": "doc", "blocks": blocks, "more": more} if blocks else {"kind": "none", "why": "This Word file has no text to show."}
        if ext in extract.TEXT_TYPES:  # .txt, .md, .csv, .tsv, .pptx, .xlsx: the text the app reads from the file
            text = extract.file_text(p)["text"]
            if not text.strip():
                return {"kind": "none", "why": "This file has no text to show (it may hold only pictures)."}
            return {"kind": "text", "text": text[:PREVIEW_CHARS], "more": max(0, len(text) - PREVIEW_CHARS)}
    except Exception:  # a damaged file: say so plainly, keep the page
        return {"kind": "none", "why": "This file could not be opened for preview."}
    return {"kind": "none", "why": "This kind of file cannot be shown here."}


def load(case_id, pictures=False):
    """-> [{no, title, note, general, sections: [{key, label, paras: [(no, text)], figures: [(n, alt)] (slots still empty),
    placed: {n: {name, uri}} (only with pictures=True), review, level (the top flag level), reasons: [{level, reason}],
    sources: [{kind: paper|standard, text}] (what this section cites)}], files, refs (see sources())}]
    figures = slots with no client picture. Only episodes that have draft text. review = the applicant must check it.
    stamp = changes whenever anything that goes into the Word file changes (text, placed pictures, review lines), so a cached .docx is never stale."""
    out = []
    for n in CES:
        texts = {s["key"]: outline.load_text(case_id, n, s["key"]) for s in templates.SECTIONS}
        if not any(t.strip() for t in texts.values()):
            continue
        found = rules.check_ce(texts)
        flags = draft.review_flags(case_id, n)  # the same call the Word export uses
        got = set(figures.placements(case_id, n))  # cheap: which slots found a client picture
        placed = _placed(case_id, n) if pictures else {}
        nums = {}
        for no, key, par in rules.number_paragraphs(texts):
            nums.setdefault(key, []).append((no, par))
        used, cite = sources(case_id, n), {}
        for r in used["refs"]:  # small tags beside the section that cites a reference (files name no section)
            cite.setdefault(r["section"], []).append({"kind": r["kind"], "text": r["text"]})
        secs = []
        for s in templates.SECTIONS:
            key, text = s["key"], texts[s["key"]]
            if key in templates.OPTIONAL and not text.strip():
                continue
            reasons = _flags(flags.get(key, []))
            mine = {int(a): b.strip() for a, b in FIGURE.findall(text)}
            secs.append({"key": key, "label": s["label"], "paras": nums.get(key, []),
                         "figures": [(a, b) for a, b in mine.items() if a not in got and a not in placed],
                         "placed": {a: placed[a] for a in mine if a in placed},
                         "review": key in flags, "level": top_level([r["level"] for r in reasons]), "reasons": reasons,
                         "sources": cite.get(key, [])})
        out.append({"no": n, "title": _title(case_id, n), "note": NOTE, "sections": secs, "files": used["files"], "refs": used["refs"],
                    "missing": facts.missing_fields(facts.get_facts(case_id, n)),
                    "general": [f.message for f in found if f.section is None and f.severity in ("error", "warn")][:4],
                    "stamp": hashlib.md5(("".join(texts.values()) + repr(sorted(got)) + repr(flags)
                                          + repr(draft.sections_reviewed(case_id, n))).encode()).hexdigest()})
    return out


def _title(case_id, n):
    return (facts.get_facts(case_id, n)["fields"].get("title")
            or (projects.for_ce(case_id, n) or {}).get("title") or f"Career Episode {n}")


def docx_bytes(case_id, n):
    return export.export_ce(case_id, n).read_bytes()


def review_state(case_id, n):
    """The applicant's review of one episode: {ticked: [section keys], by: the name used last, blockers: [plain reasons the
    clean Word file is not ready yet] (empty = ready)}."""
    ticks = draft.sections_reviewed(case_id, n)
    last = max(ticks.values(), key=lambda t: t["at"], default={})
    return {"ticked": sorted(ticks), "by": last.get("by", ""), "blockers": export.clean_blockers(case_id, n),
            "working": export.reviewed_blockers(case_id, n)}


def set_review(case_id, n, key, by, on):
    """Tick (a name is needed) or take back one section's tick. ValueError with a plain message when it cannot be saved."""
    if on:
        draft.mark_reviewed(case_id, n, key, by)
    else:
        draft.unmark_reviewed(case_id, n, key)


def clean_docx_bytes(case_id, n):
    """The clean Word file. ValueError (plain message) while a section is not ticked."""
    return export.export_ce(case_id, n, clean=True, finalise_copy=False).read_bytes()


def finalise(case_id, n):
    export.finalise(case_id, n)


def reviewed_docx_bytes(case_id, n):
    return export.export_ce(case_id, n, reviewed=True).read_bytes()


def missing_info(cid, n):
    return completion.gaps(cid, n), completion.can_undo(cid, n)


def preview_missing(cid, n, answers, polish=False, omit=()):
    proposal = completion.propose(cid, n, answers, polish=polish, omit=omit)
    return proposal, completion.changes(cid, n, proposal)


def accept_missing(cid, n, proposal):
    return completion.apply(cid, n, proposal)


def undo_missing(cid, n):
    completion.undo(cid, n)
