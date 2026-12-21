"""SQLite + file storage. One DB file at data/app.db. Safe to import from any page or test."""
import json
import re
import sqlite3
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
DB_PATH = DATA / "app.db"

SLOTS = {
    "transcript": "Transcripts (diploma / bachelor / master)",
    "resume": "Resume / CV",
    "letter": "Reference / experience letters",
    "project": "Own project files and own earlier drafts",
    "draft": "The client's own drafted CE reports (Word)",
}
GATES = {
    "G1": "Transcript + CV verified",
    "G2": "Own projects + documents verified",
    "G3": "Work-based project matches reference letter",
    "G4": "Final CE QA",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS cases(
  id TEXT PRIMARY KEY, name TEXT NOT NULL, discipline TEXT DEFAULT 'Mechanical',
  notes TEXT DEFAULT '', created_at TEXT);
CREATE TABLE IF NOT EXISTS files(
  id INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT NOT NULL, slot TEXT NOT NULL,
  filename TEXT NOT NULL, path TEXT NOT NULL, mime TEXT, added_at TEXT);
CREATE TABLE IF NOT EXISTS kv(
  case_id TEXT NOT NULL, key TEXT NOT NULL, value TEXT, updated_at TEXT,
  PRIMARY KEY(case_id, key));
CREATE TABLE IF NOT EXISTS gates(
  case_id TEXT NOT NULL, gate TEXT NOT NULL, by TEXT, at TEXT, note TEXT,
  PRIMARY KEY(case_id, gate));
CREATE TABLE IF NOT EXISTS sources(
  id INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT, type TEXT, title TEXT, authors TEXT,
  year INTEGER, doi TEXT, url TEXT, local_path TEXT, found_via TEXT, retrieved_at TEXT,
  used_in TEXT DEFAULT '[]', verified INTEGER DEFAULT 0, verified_by TEXT);
CREATE TABLE IF NOT EXISTS usage(
  id INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT, step TEXT, model TEXT,
  in_tokens INTEGER, out_tokens INTEGER, at TEXT, cached_tokens INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS users(
  name TEXT PRIMARY KEY COLLATE NOCASE, pw_hash TEXT NOT NULL, created_at TEXT);
CREATE TABLE IF NOT EXISTS sessions(
  token_hash TEXT PRIMARY KEY, user TEXT NOT NULL, expires_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS login_fails(user TEXT NOT NULL, at INTEGER NOT NULL);
"""


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


_READY = set()  # database files already prepared (folder made, WAL on): that work is done once, not on every query


def conn():
    first = DB_PATH not in _READY
    if first:
        DATA.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    if first:
        c.execute("PRAGMA journal_mode=WAL")  # WAL is saved inside the database file, so once per file is enough
        _READY.add(DB_PATH)
    return c


def init_db():
    with conn() as c:
        c.executescript(SCHEMA)
        if "cached_tokens" not in [r["name"] for r in c.execute("PRAGMA table_info(usage)")]:  # database from before
            c.execute("ALTER TABLE usage ADD COLUMN cached_tokens INTEGER DEFAULT 0")


def _rows(sql, args=()):
    with conn() as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


# ---- cases -------------------------------------------------------------
def normalize_code(code):
    """'ps 0011', 'ps-0011', 'PS0011' -> 'PS-0011'. A client is saved under a code, never under the client's name.
    ValueError (plain message) when the text is not letters followed by numbers."""
    s = re.sub(r"[\s_]+", "-", str(code or "").strip().upper())
    m = re.fullmatch(r"([A-Z]{1,6})-?(\d{1,8})", s)
    if not m:
        raise ValueError("Use a client code like PS-0011 or AD-556: letters, a dash, then numbers. "
                         "Do not type the client's name.")
    return f"{m.group(1)}-{m.group(2)}"


def _case(r):
    return {**r, "code": r["name"]}  # the 'name' column holds the code


def create_case(code, discipline="Mechanical", notes=""):
    """New client saved under a code like PS-0011. The code is unique. -> case_id."""
    init_db()
    code = normalize_code(code)
    with conn() as c:
        if c.execute("SELECT 1 FROM cases WHERE name=?", (code,)).fetchone():
            raise ValueError(f"The code {code} is already used. Pick another one.")
        cid = f"{code.lower()}-{uuid.uuid4().hex[:6]}"
        c.execute("INSERT INTO cases(id,name,discipline,notes,created_at) VALUES(?,?,?,?,?)",
                  (cid, code, discipline, notes, now()))
    return cid


def next_code(prefix):
    """The next free code for a prefix: PS with PS-0011 in use gives PS-0012."""
    prefix = re.sub(r"[^A-Z]", "", str(prefix or "").upper())[:6]
    if not prefix:
        raise ValueError("Give the letters of the code, for example PS.")
    used = [int(m.group(1)) for r in list_cases()
            if (m := re.fullmatch(prefix + r"-(\d+)", r["name"]))]
    return f"{prefix}-{max(used, default=0) + 1:04d}"


def list_cases():
    init_db()
    return [_case(r) for r in _rows("SELECT * FROM cases ORDER BY created_at DESC")]


def find_cases(query=""):
    """Cases whose code contains the text, ignoring case, spaces and dashes: 'ps-0011', 'PS 0011' and '0011' all find
    PS-0011. An empty query gives every case."""
    key = re.sub(r"[^a-z0-9]", "", str(query or "").lower())
    return [c for c in list_cases() if key in re.sub(r"[^a-z0-9]", "", c["name"].lower())]


def get_case_by_code(code):
    try:
        code = normalize_code(code)
    except ValueError:
        return None
    return next((c for c in list_cases() if c["name"] == code), None)


def get_case(case_id):
    r = _rows("SELECT * FROM cases WHERE id=?", (case_id,))
    return _case(r[0]) if r else None


def set_notes(case_id, notes):
    with conn() as c:
        c.execute("UPDATE cases SET notes=? WHERE id=?", (notes, case_id))


def case_dir(case_id):
    d = DATA / "cases" / case_id
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---- files -------------------------------------------------------------
def add_file(case_id, slot, filename, data: bytes, mime=None):
    assert slot in SLOTS, f"unknown slot {slot}"
    safe = re.sub(r"[^A-Za-z0-9._ -]", "_", filename) or "file"
    folder = case_dir(case_id) / "uploads" / slot
    folder.mkdir(parents=True, exist_ok=True)
    path, n = folder / safe, 1
    while path.exists():
        path = folder / f"{path.stem.split('__')[0]}__{n}{Path(safe).suffix}"
        n += 1
    path.write_bytes(data)
    with conn() as c:
        cur = c.execute("INSERT INTO files(case_id,slot,filename,path,mime,added_at) VALUES(?,?,?,?,?,?)",
                        (case_id, slot, safe, str(path), mime, now()))
        fid = cur.lastrowid
    return {"id": fid, "case_id": case_id, "slot": slot, "filename": safe, "path": str(path), "mime": mime}


def list_files(case_id, slot=None):
    if slot:
        return _rows("SELECT * FROM files WHERE case_id=? AND slot=? ORDER BY id", (case_id, slot))
    return _rows("SELECT * FROM files WHERE case_id=? ORDER BY id", (case_id,))


def remove_file(file_id):
    r = _rows("SELECT path FROM files WHERE id=?", (file_id,))
    if r:
        Path(r[0]["path"]).unlink(missing_ok=True)
    with conn() as c:
        c.execute("DELETE FROM files WHERE id=?", (file_id,))


# ---- key/value JSON (profile, projects, facts:<n>, section:<n>:<key> ...) ----
def kv_get(case_id, key, default=None):
    r = _rows("SELECT value FROM kv WHERE case_id=? AND key=?", (case_id, key))
    return json.loads(r[0]["value"]) if r else default


def kv_set(case_id, key, value):
    with conn() as c:
        c.execute("INSERT INTO kv(case_id,key,value,updated_at) VALUES(?,?,?,?) "
                  "ON CONFLICT(case_id,key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                  (case_id, key, json.dumps(value, ensure_ascii=True), now()))


def kv_keys(case_id, prefix=""):
    return [r["key"] for r in _rows("SELECT key FROM kv WHERE case_id=? AND key LIKE ? ORDER BY key",
                                    (case_id, prefix + "%"))]


# ---- review gates -----------------------------------------------------------
def gate_set(case_id, gate, by, note=""):
    assert gate in GATES
    with conn() as c:
        c.execute("INSERT INTO gates(case_id,gate,by,at,note) VALUES(?,?,?,?,?) "
                  "ON CONFLICT(case_id,gate) DO UPDATE SET by=excluded.by, at=excluded.at, note=excluded.note",
                  (case_id, gate, by, now(), note))


def gate_clear(case_id, gate):
    with conn() as c:
        c.execute("DELETE FROM gates WHERE case_id=? AND gate=?", (case_id, gate))


def gates(case_id):
    """{'G1': {by, at, note} or None, ...}"""
    done = {r["gate"]: r for r in _rows("SELECT * FROM gates WHERE case_id=?", (case_id,))}
    return {g: done.get(g) for g in GATES}


# ---- LLM usage -------------------------------------------------------------
def usage_add(case_id, step, model, in_tokens, out_tokens, cached_tokens=0):
    """cached_tokens = the part of in_tokens the provider served from its cache (billed far cheaper)."""
    with conn() as c:
        c.execute("INSERT INTO usage(case_id,step,model,in_tokens,out_tokens,at,cached_tokens) VALUES(?,?,?,?,?,?,?)",
                  (case_id, step, model, in_tokens, out_tokens, now(), cached_tokens))


def usage_since(stamp):
    """[(model, in_tokens, out_tokens)] of every call logged at or after `stamp` ('YYYY-MM-DD HH:MM:SS'), one row per model."""
    return [(r["model"], r["in_t"], r["out_t"]) for r in _rows(
        "SELECT model, SUM(in_tokens) in_t, SUM(out_tokens) out_t FROM usage WHERE at >= ? GROUP BY model", (stamp,))]


def usage_summary(case_id=None):
    sel = ("SELECT step, model, COUNT(*) calls, SUM(in_tokens) in_t, SUM(out_tokens) out_t, "
           "SUM(cached_tokens) cached_t FROM usage")
    if case_id:
        return _rows(sel + " WHERE case_id=? GROUP BY step, model", (case_id,))
    return _rows(sel + " GROUP BY step, model")
