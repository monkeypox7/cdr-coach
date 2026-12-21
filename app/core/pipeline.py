"""Wizard pipeline: where the client is in the 6 steps, the automatic analysis run, and what to clear when the user
goes back and changes input. Reads real data every time (no stored step flags). No UI code here.
"""
import queue
import re
import threading
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

from . import db, draft, extract, facts, facts_fill, figures, import_draft, llm, outline, projects, rules, shrink, sources, templates

STEPS = ["documents", "details", "projects", "questions", "drafts", "download"]
CES = (1, 2, 3)
WORKERS = 3  # Career Episodes written side by side


def _pack(case_id):
    return db.DATA / "cases" / case_id / "output" / "pack.zip"


_DONE = {
    "documents": lambda c: bool(db.list_files(c, "transcript") and db.list_files(c, "resume")
                                and db.kv_get(c, "profile")),
    "details": lambda c: (db.kv_get(c, "profile") or {}).get("confirmed") is True,
    "projects": lambda c: projects.readiness(projects.load(c))[0],
    "questions": lambda c: not facts.g2_blockers(c),
    "drafts": lambda c: all(outline.load_text(c, n, s["key"]).strip() for n in CES for s in templates.SECTIONS
                            if s["key"] not in templates.OPTIONAL),
    "download": lambda c: _pack(c).exists(),
}


def status(case_id):
    """{step: 'done' | 'active' | 'todo'}. The first step not done is active, every later one is todo."""
    out, active = {}, False
    for step in STEPS:
        if active:
            out[step] = "todo"
        elif _DONE[step](case_id):
            out[step] = "done"
        else:
            out[step], active = "active", True
    return out


def summary(case_id):
    """The small facts the wizard shows."""
    profile = db.kv_get(case_id, "profile") or {}
    plist = projects.load(case_id)
    return {
        "files": {slot: len(db.list_files(case_id, slot)) for slot in db.SLOTS},
        "education": len(profile.get("education") or []),
        "employment": len((profile.get("cv") or {}).get("employment") or []),
        "candidates": len(plist),
        "selected": sum(1 for p in plist if p.get("selected")),
        "missing": {n: len(facts.missing_fields(facts.get_facts(case_id, n))) for n in CES},
        "words": {n: sum(rules.count_words(outline.load_text(case_id, n, s["key"])) for s in templates.SECTIONS)
                  for n in CES},
        "sources": len(sources.list_sources(case_id)),
    }


def analyze(case_id, on_progress=None, force=False, ask=True):
    """Read the documents, find the client's projects, pick 3, prepare questions. Safe to run again.
    -> {ok, errors, profile_flags, candidates, selected, questions}. A failed stage adds a plain message and the
    later stages still run. A confirmed profile is kept unless force=True. ask=False skips the question list
    (Phase 1 reads the Fact Sheet from the documents instead)."""
    errors = []
    res = {"profile_flags": 0, "candidates": 0, "selected": 0, "questions": 0}
    labels = ["Reading documents", "Finding the client's projects", "Choosing the three best matches",
              "Preparing questions"]

    def stage(i, message, fn):
        if on_progress:
            on_progress(labels[i], i / len(labels))
        try:
            fn()
        except (shrink.FileTooBig, llm.DailyLimit) as e:  # the reason is plain and the user can act on it
            errors.append(str(e))
        except Exception:  # a plain message for the user; the next stage may still work
            errors.append(message)

    def read():
        old = db.kv_get(case_id, "profile") or {}
        if old.get("confirmed") and not force:
            res["profile_flags"] = len(old.get("flags") or [])
            return
        res["profile_flags"] = len(extract.build_profile(case_id)["flags"])
        db.gate_clear(case_id, "G1")

    def find():
        res["candidates"] = len(projects.find_candidates(case_id))

    def choose():
        plist = projects.load(case_id)
        real = [p for p in plist if p.get("evidence")]
        if len(real) >= 3 and not any(p.get("selected") for p in plist):  # the 3 easiest design projects
            projects.assign(case_id, {n: p["id"] for n, p in zip(CES, projects.pick_three(plist))})

    def ask_questions():
        for p in projects.load(case_id):
            if p.get("selected") and p.get("ce_no"):
                try:
                    qs = facts.generate_questions(case_id, p)
                    facts.add_questions(case_id, p["ce_no"], qs)
                    res["questions"] += len(qs)
                except Exception:
                    errors.append(f"Could not prepare the questions for CE {p['ce_no']}. Please try again.")

    if not (db.list_files(case_id, "transcript") and db.list_files(case_id, "resume")):
        errors.append("Upload at least one transcript and one resume.")
    stage(0, "Could not read the documents. Please try again.", read)
    stage(1, "Could not find the projects. Please try again.", find)
    stage(2, "Could not choose the three projects. Please pick them by hand.", choose)
    if ask:
        stage(3, "Could not prepare the questions. Please try again.", ask_questions)
    res["selected"] = sum(1 for p in projects.load(case_id) if p.get("selected"))
    if on_progress:
        on_progress("Done", 1.0)
    return {"ok": not errors, "errors": errors, **res}


def _plural(n, word):
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


class _Stopped(BaseException):
    """A worker saw the caller cancel. A BaseException so the 'except Exception' blocks around it cannot swallow it."""


def _merge_notes(old, new):
    """The saved notes plus new details, never instead of them (the details box starts empty, so a new text is an
    addition, not a correction). The same text twice is kept once."""
    old, new = (old or "").strip(), (new or "").strip()
    return old if not new or new in old else f"{old}\n\n{new}" if old else new


def generate_all(case_id, details="", attested_by="", on_progress=None, overwrite=True, keep_edits=True,
                 replace_untracked=False):
    """Phase 1 in one call: read the documents, pick the 3 projects, fill the 3 Fact Sheets from the documents plus
    the details text, record the own-work confirmation, write the 3 drafts. The 3 CEs run side by side.
    on_progress(label, fraction 0..1) is always called from the calling thread, and the fraction never goes down.
    -> {1|2|3: {"ok": True, sections, thin, findings, still_missing} | {"ok": False, "skipped"|"error": plain message}}.
    A CE without a real project is skipped. A project with no facts yet is written as visible [MISSING] blanks, never
    padded and never invented. Raises ValueError (plain message) when a
    transcript, a resume or the confirming name is missing. overwrite=True replaces earlier draft text, except
    (keep_edits=True) a section whose text was changed after this app wrote it: that one is kept, with its review tick,
    and listed in the CE's "kept_edited". So is a section with text but no record of this app writing it (a draft from
    before records were kept): "kept_untracked", replaced only with replace_untracked=True. keep_edits=False replaces
    everything. New details are added to the saved notes, never instead of them, and an existing own-work confirmation
    keeps its name and date. When on_progress raises (Cancel), the workers stop before they save the next draft (a draft
    already being saved is finished)."""
    attested_by = (attested_by or "").strip()
    if not attested_by:
        raise ValueError("Enter the name of the person who confirms the client did this work.")
    if not (db.list_files(case_id, "transcript") and db.list_files(case_id, "resume")):
        raise ValueError("Upload at least one transcript and one resume.")
    say = on_progress or (lambda label, frac=0.0: None)
    notes = _merge_notes((db.get_case(case_id) or {}).get("notes", ""), details)
    if notes != ((db.get_case(case_id) or {}).get("notes") or ""):
        db.set_notes(case_id, notes)

    try:
        llm.check_budget()  # today's Gemini cap is reached: say so at once, before any file is read
    except llm.DailyLimit as ex:
        raise ValueError(str(ex)) from None
    asked = _requested(details)
    if not asked:
        raise ValueError("The Details text skips every Career Episode. Remove the 'only' or 'skip' line and generate again.")
    pinned = import_draft.import_drafts(case_id)  # the client's drafted CE reports become the saved text, once per file
    res = analyze(case_id, lambda label, frac: say(label, frac * 0.4), ask=False)
    if pinned:
        _pin_drafts(case_id, pinned)
    plist = projects.load(case_id)
    real = [p for p in plist if p.get("evidence")]
    if real and not any(p.get("selected") for p in plist):  # fewer than 3 real projects: use what exists
        projects.assign(case_id, {n: p["id"] for n, p in zip(CES, projects.pick_three(plist))})
    out, todo = {}, []
    for n in CES:
        if n not in asked:
            out[n] = {"ok": False, "off": True, "skipped": "Not asked for in Details."}
        elif projects.for_ce(case_id, n):
            todo.append(n)
        else:
            out[n] = {"ok": False, "skipped": (res["errors"] or [
                f"Only {_plural(res['candidates'], 'real project')} {'was' if res['candidates'] == 1 else 'were'} "
                "found in the documents. Add the missing project in the details box and generate again."])[0]}

    events, stop = queue.Queue(), threading.Event()  # workers only put labels here; this thread calls say()

    def note(label):  # every label is also a worker's check for a Cancel, so a cancelled run writes no new draft
        if stop.is_set():
            raise _Stopped()
        events.put(label)

    def work(n):
        project = projects.for_ce(case_id, n)
        scoped = _project_details(notes, n)
        try:
            note(f"Reading the facts for Career Episode {n}")
            facts_fill.fill_facts(case_id, n, scoped if project.get("transcript_only") else _shared_details(notes, n))
            if not facts.get_facts(case_id, n)["attested_by"]:  # a confirmation already given keeps its name and date
                facts.attest(case_id, n, attested_by)
        except llm.DailyLimit as ex:
            return {"ok": False, "error": str(ex)}
        except Exception:  # plain message; the other CEs still run
            return {"ok": False, "error": f"Could not read the facts for Career Episode {n}. Please try again."}
        note(f"Drafting Career Episode {n} of 3")
        try:
            r = draft.draft_ce(case_id, n, overwrite, note, skip_held=False, keep_edited=keep_edits,
                              replace_untracked=replace_untracked)
            return {"ok": True, **r, "still_missing": facts.missing_fields(facts.get_facts(case_id, n))}
        except Exception as e:  # keep going: report this CE as failed in plain words
            return {"ok": False, "error": str(e)[:300] or type(e).__name__}

    seen, total = 0, max(1, 6 * len(todo))  # 6 labels per CE

    def drain():
        nonlocal seen
        while True:
            try:
                label = events.get_nowait()
            except queue.Empty:
                return
            seen += 1
            say(label, 0.4 + 0.59 * min(1.0, seen / total))

    with ThreadPoolExecutor(max_workers=max(1, min(WORKERS, len(todo)))) as pool:
        pending = {pool.submit(work, n): n for n in todo}
        try:
            while pending:
                finished, _ = wait(pending, timeout=0.2, return_when=FIRST_COMPLETED)
                drain()
                for fut in finished:
                    out[pending.pop(fut)] = fut.result()
        except BaseException:  # on_progress raised (Cancel): the pool waits for its workers, tell them to stop first
            stop.set()
            raise
    drain()
    figures.settle(case_id)  # a client picture matched in several CEs stays in the one where it fits best
    say("Done", 1.0)
    return {n: out[n] for n in CES}


def _pin_drafts(case_id, pinned):
    """Each drafted CE report keeps its own number: the project its file is evidence of goes to that CE, the other CEs
    keep or take the best remaining projects. A file no project cites becomes a project named after the file."""
    files = {f["id"]: f["filename"] for f in db.list_files(case_id, "draft")}
    for ce, fid in pinned.items():
        if not any(e.get("file_id") == fid for p in projects.load(case_id) for e in p.get("evidence") or []):
            try:
                projects.add_manual_candidate(case_id, files[fid].rsplit(".", 1)[0], "",
                                              f"The client's own drafted Career Episode {ce}: {files[fid]}", "own_file", fid)
            except ValueError:  # a project of that title is already listed
                pass
    plist = projects.load(case_id)
    owner = {e["file_id"]: p["id"] for p in plist for e in p.get("evidence") or [] if e.get("file_id")}
    mapping = {p["ce_no"]: p["id"] for p in plist if p.get("selected") and p.get("ce_no")}
    for ce, fid in pinned.items():
        if fid in owner:
            mapping = {k: v for k, v in mapping.items() if k != ce and v != owner[fid]}
            mapping[ce] = owner[fid]
    spare = [p["id"] for p in projects.pick_three(plist) if p["id"] not in mapping.values()]
    for n in (n for n in CES if n not in mapping):
        if spare:
            mapping[n] = spare.pop(0)
    projects.assign(case_id, mapping)


_CE_REF = re.compile(r"(?i)\b(?:ce|career\s+episode)\s*-?([123])\b")


def _requested(details):
    """The CEs this run writes. Only the text typed for this run counts (the saved notes would keep an old 'only CE 1'
    alive for ever): a line with 'only' or 'just' limits the run to the CEs it names ('generate only CE 1'), a line with
    'skip', 'except' or 'exclude' removes the CEs it names. No such line: all three."""
    def named(words):
        return {int(n) for line in re.findall(rf"(?im)^.*\b(?:{words})\b.*$", details or "") for n in _CE_REF.findall(line)}
    return (named("only|just") or set(CES)) - named("skip|except|exclude")


_DETAILS_HEAD = re.compile(r"(?im)^\s*CE\s+([123])\s+project details:\s*\r?$")

def _project_details(notes, n):
    chunks = _DETAILS_HEAD.split(notes)
    return "\n\n".join(text.strip() for no, text in zip(chunks[1::2], chunks[2::2]) if int(no) == n)


def _shared_details(notes, n):
    return "\n\n".join(filter(None, (_DETAILS_HEAD.split(notes, maxsplit=1)[0].strip(), _project_details(notes, n))))


# step -> first sign-off gate its input can invalidate (that gate and every later one are cleared)
_FIRST_GATE = {"documents": "G1", "details": "G1", "projects": "G2", "questions": "G2", "drafts": "G4"}


def reset_from(case_id, step):
    """The user went back to `step` and changed its input: drop what no longer holds. Facts, project choices and
    draft text are the user's work and stay. Clears the profile confirmation (documents, details), the sign-off
    gates from the first affected one onward, and the old download pack."""
    if step not in STEPS:
        raise ValueError(f"Unknown step {step!r}.")
    profile = db.kv_get(case_id, "profile")
    if step in ("documents", "details") and profile and profile.get("confirmed"):
        db.kv_set(case_id, "profile", {**profile, "confirmed": False})
    gates = list(db.GATES)
    for g in gates[gates.index(_FIRST_GATE[step]):] if step in _FIRST_GATE else []:
        db.gate_clear(case_id, g)
    _pack(case_id).unlink(missing_ok=True)
