"""Fill one CE's Fact Sheet from the client's own material. The whole case is read before anything is written: the
project's evidence files first, then every other uploaded file (CV, letters, transcripts, other own files) except the
ones that belong to another CE's project, plus the CV entry and the details text the team typed. A file longer than
the budget keeps its title part and its most relevant parts (never just the first pages), and nothing is skipped
silently: read_report() says what was read, where each fact came from and what could not be confirmed.
Copies only what the material says. A fact the material does not state, or whose quote is not in the files, stays
empty and shows up later as a visible [MISSING: ...] blank in the draft (CLAUDE.md boundary: never invent).
"""
import re
from pathlib import Path

from . import db, extract, facts, llm, projects

BUDGET = 120000  # characters of client text in one call (about 30k tokens); only a longer pool is cut by relevance
PASSAGE = 1500  # characters in one passage
EVIDENCE = 24000  # characters of the project's own files kept for the draft writer and the reviewer (about 6k tokens)
_CUES = ("result", "conclusion", "calculation", "verification", "corrective", "discrepancy", "failed", "limitation",
         "standard", "supervis", "team", "role", "responsib", "problem", "cause", "solved",
         "software", "parameter", "load", "mesh", "material", "design", "location", "month", "organisation",
         "university", "company")
_STD = re.compile(r"\b(?:IS|ISO|BS|ASME|ASTM|DIN|IEC|IEEE|EN)\s?\d")

SYSTEM = (
    "You copy facts about ONE engineering project into a Fact Sheet. The material is the client's own words, files "
    "and CV. Use only what the material states about this project. Never guess, infer, round or add a fact. If the "
    "material does not state a field, leave it empty ('' or []). Keep numbers, units, names, dates and standard "
    "codes exactly as written. Steps and results must be what the client did or obtained themselves; leave out "
    "work that the material gives to other people. The details text may describe several projects: use only the "
    "parts about the project named below. Use plain English, past tense for steps. Read ALL of the material before "
    "you answer, every file from start to end, the CV and the letters: an answer may sit in any of them (often near "
    "the end of a report). For every field you fill, add an entry to quotes: field = the field name, quote = the "
    "exact words copied from the material (at most 200 characters, unchanged). A field with no quote is dropped. "
    "A list field (tools, parameters, steps, results, standards, problems, methods, testing and every other list) "
    "needs one quote entry for EACH item, never one quote for the whole list: an item is kept only when a quote of its "
    "own holds all of its words and numbers. So word each item from its own quote: keep the quote's nouns, verbs and "
    "numbers, change only the tense or drop words, and add no word that the quote does not contain. "
    "Fill every field the material answers, not only the main ones. other_facts holds one short item for each further "
    "fact about this project that no other field holds (a number, a name, a decision); it needs a quote like the rest. "
    "Look for failed attempts, limitations, unexpected results, discrepancies, measurement errors or incompatible "
    "components. Link a documented problem to its investigation, confirmed cause, corrective action and observed "
    "result even when they are separated in the source. Leave unknown stages out. Preserve investigation and "
    "verification details in methods, testing or results with their own quotes. Do not turn risks into incidents."
)

_STR = {"type": "string"}
_LIST = {"type": "array", "items": {"type": "string"}}
SCHEMA = {
    "type": "object",
    "properties": {
        "title": _STR, "location": _STR, "duration": _STR, "role": _STR, "organisation": _STR,
        "team": {"type": "string", "enum": ["solo", "team", ""]}, "team_size": {"type": "integer"},
        "tools": _LIST, "parameters": _LIST, "steps": _LIST, "results": _LIST, "standards": _LIST,
        "problems": {"type": "array", "items": {"type": "object", "properties": {
            "problem": _STR, "cause": _STR, "fix": _STR}, "required": ["problem"]}},
        "creative_idea": _STR, "team_tasks": _STR,
        **{k: _LIST if k in facts.LIST_KEYS else _STR for k, _, _ in facts.EXTRA},
        "quotes": {"type": "array", "items": {"type": "object", "properties": {"field": _STR, "quote": _STR},
                                              "required": ["field", "quote"]}},
    },
}

_BY_NAME = {**{k.lower(): k for k, _, _ in facts.ALL},
            **{re.sub(r"\s*\(.*\)", "", label).lower(): k for k, label, _ in facts.ALL}}
_BY_NAME.update({"my part": "steps", "problem": "problems"})


def sources_of(case_id, project):
    """(CV entries about the project, the client's own files its evidence points to): the client material fill_facts
    reads. refs.files_used shows the same list in the app."""
    key = projects._norm(project["title"])
    cv = (db.kv_get(case_id, "profile", {}) or {}).get("cv") or {}
    mine = [m for m in cv.get("projects_mentioned") or [] if projects._norm(m.get("title", "")) == key]
    by_id = {f["id"]: f for f in db.list_files(case_id)}
    return mine, [by_id[i] for i in dict.fromkeys(e.get("file_id") for e in project.get("evidence") or []) if i in by_id]


def passages(text, size=None):
    """Text -> passages of at most `size` characters, cut at blank lines (a long block at a space). Pure."""
    size = size or PASSAGE
    out, cur = [], ""
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if len(para) > size and cur:  # keep the order: what came before the long block goes first
            out.append(cur)
            cur = ""
        while len(para) > size:
            cut = para.rfind(" ", 0, size)
            cut = cut if cut > size // 2 else size
            out.append(para[:cut].strip())
            para = para[cut:].strip()
        if not para:
            continue
        if cur and len(cur) + len(para) + 2 > size:
            out.append(cur)
            cur = ""
        cur = f"{cur}\n\n{para}" if cur else para
    return out + ([cur] if cur else [])


def _score(passage, words):
    low = passage.lower()
    return 3 * sum(w in low for w in words) + sum(c in low for c in _CUES) + (2 if _STD.search(passage) else 0)


def pick(files, words, budget=None, overhead=0):
    """files = [(bonus, [passage, ...])] -> one set of kept passage numbers per file. Everything is kept when it fits
    the budget. Otherwise each file keeps its first passage (title page, cover) and the best-scoring rest (words of
    the project, fact cues, standard codes, plus the file's bonus) fill what is left. Pure."""
    budget = BUDGET if budget is None else budget
    if sum(len(p) + overhead for _, ps in files for p in ps) <= budget:
        return [set(range(len(ps))) for _, ps in files]
    keep = [set() for _ in files]
    used = 0
    for i, (_, ps) in enumerate(files):
        if ps and used + len(ps[0]) + overhead <= budget:
            keep[i].add(0)
            used += len(ps[0]) + overhead
    ranked = sorted((-(_score(p, words) + bonus), i, j) for i, (bonus, ps) in enumerate(files)
                    for j, p in enumerate(ps) if j)
    for _, i, j in ranked:
        n = len(files[i][1][j]) + overhead
        if used + n <= budget:
            keep[i].add(j)
            used += n
    return keep


def _render(ps, kept):
    out, gap = [], 0
    for j, p in enumerate(ps):
        if j in kept:
            if gap:
                out.append(f"[... {gap} less relevant part(s) left out ...]")
                gap = 0
            out.append(p)
        else:
            gap += 1
    if gap:
        out.append(f"[... {gap} less relevant part(s) left out ...]")
    return "\n\n".join(out)


def _words(project):
    text = " ".join([project.get("title", ""), project.get("description", "")]
                    + [e.get("note", "") for e in project.get("evidence") or []]
                    + [s.get("name", "") for s in project.get("subjects") or []])
    return {w for w in re.findall(r"[a-z0-9]{4,}", text.lower())}


def _files_to_read(case_id, project):
    """[(file, own)]: the client files this CE's Fact Sheet is read from, its own evidence files first.
    - A project made from a transcript subject has no files of its own: only the transcripts are read, because
      anything else in the case describes other projects.
    - Any other project: its evidence files, the CV and the letters, and the own project files that no other
      candidate claims as evidence and the project step did not skip as someone else's work. So the facts of
      another project, or of a paper by other authors, cannot leak in. A transcript only counts when this project's
      evidence points to it: its dates and subjects describe the degree, not a project."""
    files = db.list_files(case_id)
    if project.get("transcript_only"):
        return [(f, False) for f in files if f["slot"] == "transcript"]
    own = {e.get("file_id") for e in project.get("evidence") or []}
    away = {e.get("file_id") for p in projects.load(case_id) if p["id"] != project["id"]
            for e in p.get("evidence") or []} | {s.get("file_id") for s in db.kv_get(case_id, "projects_skipped") or []}
    order = {"project": 0, "letter": 1, "resume": 2}
    keep = [f for f in files if f["id"] in own or (f["slot"] in order and not (f["slot"] == "project" and f["id"] in away))]
    keep.sort(key=lambda f: (f["id"] not in own, order.get(f["slot"], 3)))
    return [(f, f["id"] in own) for f in keep]


def _material(case_id, project, details=""):
    """(summary, CV entries, file text blocks, scanned files to attach, report, texts, evidence). report = one entry per
    file: {file, how: all | part | attached | unread, kept, total}. texts = {file name: full text} for checking quotes.
    evidence = [{file, text}]: the relevant parts of THIS project's own evidence files only (not the CV or letters
    that only sit in the pool, and nothing for a project made from a transcript subject), up to EVIDENCE characters."""
    mine = sources_of(case_id, project)[0]
    words, read, blocks, attached, report, texts = _words(project), [], [], [], [], {}
    searchable, metadata = [], {}
    for f, own in _files_to_read(case_id, project):
        path, name = Path(f["path"]), f["filename"]
        if path.suffix.lower() == ".pdf":
            pages, weak, recovered = extract.pdf_evidence(path)
            if pages:
                native = [f"[Page {i}]\n{p}" for i, p in enumerate(pages, 1) if p.strip()]
                ocr = [f"[Page {i}, local OCR, unverified]\n{recovered[i]}" for i in weak if i in recovered]
                texts[name] = "\n\n".join(native)
                ps = [f"{p.splitlines()[0]}\n{chunk}" for p in native + ocr
                      for chunk in passages(p.split("\n", 1)[1])]
                unread = [i for i in weak if i not in recovered]
                metadata[name] = {"ocr_pages": list(recovered), "unread_pages": unread}
                if unread:
                    blocks.append(f"[file] {name}\nPages {', '.join(map(str, unread))} could not be read reliably.")
                if ps:
                    read.append((name, 5 if own else 0, ps))
                    if own:
                        searchable.append((f, [p for p in ps if "local OCR, unverified]" not in p.splitlines()[0]],
                                           [p for p in ps if "local OCR, unverified]" in p.splitlines()[0]]))
                    continue
        text, attach = projects._read_file(f, 10**9)
        if attach is not None:
            if len(attached) < projects.MAX_PDFS:
                attached.append(attach)
                report.append({"file": f["filename"], "how": "attached", "kept": 1, "total": 1,
                               **metadata.get(name, {})})
                blocks.append(f"[file] {f['filename']}\n(attached as a file)")
            else:
                report.append({"file": f["filename"], "how": "unread", "kept": 0, "total": 1})
            continue
        ps = passages(text)
        if not ps:
            report.append({"file": f["filename"], "how": "unread", "kept": 0, "total": 0})
            continue
        texts[f["filename"]] = text
        read.append((f["filename"], 5 if own else 0, ps))
        if own:
            searchable.append((f, ps, []))
    if details.strip():
        texts["details typed by the team"] = details
    kept = pick([(b, ps) for _, b, ps in read], words)
    for (name, _, ps), k in zip(read, kept):
        blocks.append(f"[file] {name}\n{_render(ps, k)}")
        report.append({"file": name, "how": "all" if len(k) == len(ps) else "part", "kept": len(k), "total": len(ps),
                       **metadata.get(name, {})})
    notes = "\n".join(f"- {e.get('note', '')}" for e in project.get("evidence") or [])
    head = (f"PROJECT: {project['title']}\nType: {project.get('source_type', '')}\n"
            f"Summary found in the documents: {project.get('description') or '(none)'}\nEvidence notes:\n{notes}")
    cv_text = "\n".join(f"- {m.get('title', '')}: {m.get('description', '')}" for m in mine) or "(none)"
    entries = [(f, ps, tag) for f, native, ocr in searchable for ps, tag in ((native, False), (ocr, True)) if ps]
    headers = sum(len(f["filename"]) + (100 if tag else 12) for f, _, tag in entries)
    selection = pick([(0, ps) for _, ps, _ in entries], words, EVIDENCE - headers, overhead=48)
    evidence = [{"file": f["filename"], "file_id": f["id"], "source_stamp": _stamp(f),
                 "text": _render(ps, k), **({"unverified": True} if tag else {})}
                for (f, ps, tag), k in zip(entries, selection) if k]
    return head, cv_text, blocks, attached, report, texts, evidence


def _stamp(file):
    try:
        stat = Path(file["path"]).stat()
        return [stat.st_size, stat.st_mtime_ns]
    except OSError:
        return None


def _mock_fields(text):
    """Offline answer: only lines written like 'Tools: a; b' that name a Fact Sheet field. Nothing else is read.
    Each line is also its own quote."""
    out = {"quotes": []}
    for line in text.splitlines():
        m = re.match(r"\s*([A-Za-z][A-Za-z ]{1,40}?)\s*:\s*(.+?)\s*$", line)
        k = _BY_NAME.get(m.group(1).lower()) if m else None
        detail = {"cause": "cause", "root cause": "cause", "corrective action": "fix", "fix": "fix"}.get(
            m.group(1).lower()) if m else None
        if detail and out.get("problems"):
            out["problems"][-1][detail] = m.group(2)
            out["quotes"].append({"field": "problems", "quote": line.strip()[:200]})
        if not k:
            continue
        out["quotes"].append({"field": k, "quote": line.strip()[:200]})
        v = m.group(2)
        if k in facts.LIST_KEYS or k == "problems":
            items = [x.strip() for x in re.split(r"[;|]", v) if x.strip()]
            out[k] = [{"problem": x} for x in items] if k == "problems" else items
        elif k == "team_size":
            out[k] = int(re.sub(r"\D", "", v) or 0)
        elif k == "team":
            out[k] = v.lower() if v.lower() in ("solo", "team") else ""
        else:
            out[k] = v
    return out


def _clean(got):
    """Types the Fact Sheet accepts, from whatever the model returned."""
    out = {}
    for k, label, _ in facts.ALL:
        v = got.get(k)
        if k == "problems":
            v = [facts.join_problem(p.get("problem", ""), p.get("cause", ""), p.get("fix", ""))
                 for p in v or [] if isinstance(p, dict)]
        elif k in facts.LIST_KEYS:
            v = [str(x).strip() for x in v or [] if str(x).strip()] if isinstance(v, list) else []
        elif k == "team_size":
            v = v if isinstance(v, int) and v > 0 else 0
        elif k == "team":
            v = v if v in ("solo", "team") else ""
        else:
            v = str(v or "").strip()
        out[k] = [x for x in v if x] if isinstance(v, list) else v
    return out


def _sq(s):
    return re.sub(r"[^a-z0-9]+", "", str(s).lower())


_GLUE = {"was", "were", "the", "and", "with", "for", "from", "that", "this", "have", "has", "had", "been"}


_SOLO_WORDS = re.compile(r"\b(?:solo|sole|alone|individual(?:ly)?|independent(?:ly)?|myself|on my own)\b", re.I)
_TEAM_WORDS = re.compile(r"\b(?:team|group|members?|colleagues|together)\b", re.I)


def _backed(value, quotes):
    if value in ("solo", "team"):  # a label, not the client's words: "my own individual project" backs "solo"
        return any((_SOLO_WORDS if value == "solo" else _TEAM_WORDS).search(q) for q in quotes)
    tokens = lambda text: {w for w in re.findall(r"[^\W\d_]+", str(text).casefold()) if len(w) > 1} - _GLUE
    words = tokens(value)
    numbers = re.findall(r"[+\-]?\d+(?:,\d{3})*(?:\.\d+)?", str(value))
    if not words and not numbers:
        return False
    for quote in quotes:
        have = set(re.findall(r"[+\-]?\d+(?:,\d{3})*(?:\.\d+)?", quote))
        if words <= tokens(quote) and set(numbers) <= have:
            return True
    return False


def verify(got, quotes, texts, unchecked=False):
    """Keep only the facts the client's files confirm. got = cleaned model fields, quotes = [{field, quote}],
    texts = {file name: full text}. -> (kept, found, unconfirmed).
    A field is confirmed when one of its quotes (4+ letters or digits, spaces and punctuation ignored) is in a file
    text and every number in the value is in the confirmed quotes; a list field drops only the items that fail.
    found = {field: [file names]}. unconfirmed = field keys that lost a value. unchecked=True means a scanned file went
    to the model as a picture, which the app cannot search: a field the texts do not confirm is then kept and marked
    "scanned file (not checked)". Pure."""
    pool = {name: _sq(t) for name, t in texts.items()}
    kept, found, bad = {}, {}, []
    for k, v in got.items():
        if not v:
            kept[k] = v
            continue
        hits = [(q["quote"], [n for n, t in pool.items() if _sq(q["quote"]) in t])
                for q in quotes if q.get("field") == k and isinstance(q.get("quote"), str) and len(_sq(q["quote"])) >= 4]
        hits = [(q, names) for q, names in hits if names]
        if not hits:
            if unchecked:
                kept[k], found[k] = v, ["scanned file (not checked)"]
            else:
                kept[k] = [] if isinstance(v, list) else 0 if isinstance(v, int) else ""
                bad.append(k)
            continue
        match = [q for q, _ in hits]
        if isinstance(v, list):
            if k == "problems":
                checked = []
                for x in v:
                    pr, ca, fx = (p if _backed(p, match) else "" for p in facts.split_problem(x))
                    if pr:
                        checked.append(facts.join_problem(pr, ca, fx))
                kept[k] = checked
            else:
                kept[k] = [x for x in v if _backed(x, match)]
            if kept[k] != v:
                bad.append(k)
        elif not _backed(v, match):
            kept[k] = 0 if isinstance(v, int) else ""
            bad.append(k)
        else:
            kept[k] = v
        if kept[k]:
            found[k] = sorted({n for _, names in hits for n in names})
    return kept, found, bad


def summarize(report):
    """One plain line: what was read for the Fact Sheet. Pure."""
    n = {h: sum(1 for r in report if r["how"] == h) for h in ("all", "part", "attached", "unread")}
    bits = [f"{n['all']} in full" if n["all"] else "", f"{n['part']} only the most relevant parts" if n["part"] else "",
            f"{n['attached']} scanned, attached for inspection and unverified" if n["attached"] else "",
            f"{n['unread']} could not be read" if n["unread"] else ""]
    ocr = sum(len(r.get("ocr_pages", [])) for r in report)
    unread = sum(len(r.get("unread_pages", [])) for r in report)
    if ocr:
        bits.append(f"{ocr} page(s) recovered by OCR, awaiting confirmation")
    if unread:
        bits.append(f"{unread} page(s) could not be read")
    return f"{len(report)} file(s) read: " + ", ".join(b for b in bits if b) + "." if report else "No file was read."


def read_report(case_id, ce_no):
    """For the UI: what the last Fact Sheet reading of this CE covered, or None.
    {files: [{file, how, kept, total}], found: {label: [file names]}, unconfirmed: [labels], summary}."""
    saved = db.kv_get(case_id, f"facts_src:{ce_no}")
    pid = (projects.for_ce(case_id, ce_no) or {}).get("id")
    return {**saved, "summary": summarize(saved["files"])} if saved and saved.get("project_id") == pid else None


def evidence_text(case_id, ce_no, verified_only=False, ocr_only=False):
    """The client's own words from this project's own evidence files, as the draft writer and the reviewer read them
    ('' when none were saved, or the project of this CE changed since). Saved by fill_facts in kv evidence:<ce_no>."""
    saved = db.kv_get(case_id, f"evidence:{ce_no}")
    pid = (projects.for_ce(case_id, ce_no) or {}).get("id")
    if not saved or saved.get("project_id") != pid:
        return ""
    files = {f["id"]: f for f in db.list_files(case_id)}
    allowed = {x.get("file_id") for x in (projects.for_ce(case_id, ce_no) or {}).get("evidence", [])}
    unverified = " (OCR transcription, unverified. Use only as a locator for applicant confirmation.)"
    text = "\n\n".join(f"[file] {x['file']}{unverified if x.get('unverified') else ''}\n{x['text']}"
                       for x in saved.get("files") or [] if (not verified_only or not x.get("unverified"))
                       and (not ocr_only or x.get("unverified"))
                       and ("file_id" not in x or (x["file_id"] in allowed and x["file_id"] in files
                            and _stamp(files[x["file_id"]]) == x.get("source_stamp"))))
    return text if len(text) <= EVIDENCE else text[:EVIDENCE].rsplit("\n", 1)[0].rstrip()


def fill_facts(case_id, ce_no, details=""):
    """Fill the Fact Sheet of CE `ce_no` from the client's material. Answers a person already gave are never
    overwritten. A value is kept only when a quote from the model is found in the client's files (see verify).
    -> {"filled": [labels], "still_missing": [labels], "unconfirmed": [labels]}. ValueError when no project is
    assigned."""
    project = projects.for_ce(case_id, ce_no)
    if not project:
        raise ValueError(f"No project is assigned to Career Episode {ce_no}.")
    head, cv_text, blocks, attached, report, texts, evidence = _material(case_id, project, details)
    db.kv_set(case_id, f"evidence:{ce_no}", {"project_id": project["id"], "files": evidence})  # also on a repeat run
    prompt = (head + f"\n\nCV ENTRIES ABOUT THIS PROJECT:\n{cv_text}\n\nOWN FILES:\n"
              + ("\n\n".join(blocks) or "(none)") + f"\n\nDETAILS FROM THE TEAM (may cover several projects):\n"
              + (details.strip() or "(none)") + "\n\nFIELDS TO FILL (leave empty what is not stated):\n"
              + "\n".join(f"- {k}: {q}" for k, _, q in facts.ALL))
    f = facts.get_facts(case_id, ce_no)
    fp = llm.fingerprint(llm.models(), SYSTEM, prompt, *(b for b, _ in attached))
    if db.kv_get(case_id, f"facts_fp:{ce_no}") == fp and any(f["fields"].values()):  # same material: nothing new
        return {"filled": [], "still_missing": facts.missing_fields(f),
                "unconfirmed": (read_report(case_id, ce_no) or {}).get("unconfirmed", [])}
    mock_text = "\n".join([details] + [b for b in blocks])
    raw = llm.call("facts", prompt, system=SYSTEM, schema=SCHEMA, files=attached, case_id=case_id,
                   mock=lambda: _mock_fields(mock_text))
    raw = raw if isinstance(raw, dict) else {}
    quotes = [q for q in raw.get("quotes") or [] if isinstance(q, dict)]
    got, found, bad = verify(_clean(raw), quotes, texts)
    fl, filled = f["fields"], []
    for k, label, _ in facts.ALL:
        v = got.get(k)
        if v and not fl.get(k):
            fl[k] = v
            filled.append(label)
    if not fl["title"] and not project.get("transcript_only"):
        # the title is a literal copy from the client's own material; a coursework entry made from one transcript
        # subject has no real project title yet, so the blank stays visible
        fl["title"] = project["title"]
        filled.append(facts.LABEL["title"])
    f = facts.save_facts(case_id, ce_no, f)
    unconfirmed = [facts.LABEL[k] for k in bad]
    db.kv_set(case_id, f"facts_src:{ce_no}", {"project_id": project["id"], "files": report, "unconfirmed": unconfirmed,
                                              "found": {facts.LABEL[k]: names for k, names in found.items()}})
    if any(got.values()) or bad:  # an empty answer may be a failed read: ask again next time
        db.kv_set(case_id, f"facts_fp:{ce_no}", fp)
    return {"filled": filled, "still_missing": facts.missing_fields(f), "unconfirmed": unconfirmed}
