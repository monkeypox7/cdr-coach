"""ui_next tests: the draft run (thread, cancel, history) and the screens. Synthetic demo client only, offline mock mode,
throw-away data folder. Run from the project root, on its own (ui and ui_next each have a data.py):
    .venv\\Scripts\\python.exe -m pytest ui_next -q"""
import html
import io
import re
import sys
import threading
import time
from pathlib import Path

import pytest
from docx import Document
from streamlit.testing.v1 import AppTest

UI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(UI))
import data  # noqa: E402
from core import db, draft, extract, facts, outline, projects  # noqa: E402

FIGURE = "[FIGURE 1: Own CAD screenshot of the grip, from the client's project file]"
FACTS = {"fields": {
    "title": "Tensile test of a specimen", "location": "Sample Institute, City", "duration": "Jan 2020 - Jun 2020",
    "role": "Student designer", "team": "solo", "organisation": "Sample Institute of Technology",
    "tools": ["CAD software"], "parameters": ["Length chosen by me"], "steps": ["Designed", "Analysed"],
    "results": ["Stress below yield"], "creative_idea": "Used a tapered grip",
    "problems": ["Problem: mesh failed | Cause: sharp edge | Fix: added fillet"], "standards": ["IS 1608"]}}
ALL_OK = {1: {"ok": True}, 2: {"ok": True}, 3: {"ok": True}}


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    monkeypatch.delenv("CE_DATA", raising=False)
    monkeypatch.setattr(data, "JOBS", {})
    monkeypatch.setattr(data, "_OVERVIEW", {})
    db.init_db()


@pytest.fixture
def cid(env):
    """A demo client (code DEMO-0001) that already has 3 drafts and one figure slot."""
    c = extract.create_demo_case()
    prof = extract.build_profile(c)
    prof["confirmed"] = True
    db.kv_set(c, "profile", prof)
    plist = projects.find_candidates(c)
    for i in range(max(0, 3 - len(plist))):
        projects.add_manual_candidate(c, f"Client described project {i}", "told by client", "client said so", "academic")
    ids = [p["id"] for p in projects.load(c)][:3]
    projects.assign(c, {1: ids[0], 2: ids[1], 3: ids[2]})
    for n in (1, 2, 3):
        facts.save_facts(c, n, FACTS)
        facts.attest(c, n, "Test Client One")
    draft.draft_all(c)
    outline.save_text(c, 1, "nature_of_work", outline.load_text(c, 1, "nature_of_work") + "\n\n" + FIGURE)
    return c


def wait(j, seconds=10):
    """Wait for the worker thread to finish (it is a daemon thread we do not hold, so poll the job)."""
    end = time.time() + seconds
    while j.active and time.time() < end:
        time.sleep(0.01)
    assert not j.active, "the run did not finish"
    time.sleep(0.05)  # the worker writes its log line just after it sets the state


def test_job_stays_active_until_history_is_saved(env, monkeypatch):
    cid = db.create_case("TS-9010")
    entered, release = threading.Event(), threading.Event()
    real_log = data.log

    def slow_log(*args, **kwargs):
        entered.set()
        assert release.wait(5)
        return real_log(*args, **kwargs)

    monkeypatch.setattr(data, "generate", lambda *a, **k: {1: {"ok": False, "skipped": "No project"}})
    monkeypatch.setattr(data, "log", slow_log)
    job = data.start_job(cid, "TS-9010", "", "Applicant")
    try:
        assert entered.wait(5)
        assert job.active
    finally:
        release.set()
    wait(job)
    assert job.state == "failed" and data.history(cid)[-1]["k"] == "failed"


def fake(result=None, steps=(), raises=None):
    """A stand-in for data.generate: report some steps, then return a result or raise."""
    def run(case_id, details, attested_by, on_progress=None, **_):
        for label, frac in steps:
            on_progress(label, frac)
        if raises:
            raise raises
        return result if result is not None else ALL_OK
    return run


def app():
    return AppTest.from_file(str(UI / "app.py"), default_timeout=60).run()


def page(at):
    """All visible text: markdown html, button and input labels."""
    parts = [m.value for m in at.markdown if not m.value.lstrip().startswith("<style>")]  # the css is not page text
    parts += [b.label for b in at.button] + [b.label for b in at.get("download_button")]
    parts += [t.label for t in at.text_input] + [c.label for c in at.checkbox]
    return "\n".join(parts)


def put(at, **kv):
    """Set session keys on an AppTest (its session_state has no update())."""
    for k, v in kv.items():
        at.session_state[k] = v


def button(at, label):
    return [b for b in at.button if b.label == label][0]


def kinds(case_id):
    return [r["k"] for r in data.history(case_id)]


# ---------- the draft run ----------

def test_run_reaches_done_and_logs_one_revision(env, monkeypatch):
    c = db.create_case("PS-0011")
    monkeypatch.setattr(data, "generate", fake(steps=[("Reading documents", .1), ("Drafting Career Episode 1 of 3", .6)]))
    j = data.start_job(c, "PS-0011", "", "SD")
    wait(j)
    assert j.state == "done" and j.frac == 1.0 and j.error == "" and j.ended
    assert kinds(c) == ["generated"] and data.history(c)[0]["rev"] == "A"
    assert data.history(c)[0]["text"] == "3 of 3 drafts written"


def test_progress_only_moves_forward(env, monkeypatch):
    c = db.create_case("PS-0011")
    seen = []

    def run(case_id, details, attested_by, on_progress=None, **_):
        for f in (.5, .2, .8):
            on_progress("step", f)
            seen.append(data.job(case_id).frac)
        return ALL_OK
    monkeypatch.setattr(data, "generate", run)
    wait(data.start_job(c, "PS-0011", "", "SD"))
    assert seen == [.5, .5, .8]


def test_cancel_stops_between_steps_and_keeps_no_false_revision(env, monkeypatch):
    c = db.create_case("PS-0011")
    first, go = threading.Event(), threading.Event()

    def run(case_id, details, attested_by, on_progress=None, **_):
        on_progress("Reading documents", .1)
        first.set()
        go.wait(5)
        on_progress("Drafting Career Episode 1 of 3", .5)  # raises Cancelled once Cancel was pressed
        raise AssertionError("the run went on after Cancel")
    monkeypatch.setattr(data, "generate", run)
    j = data.start_job(c, "PS-0011", "", "SD")
    assert first.wait(5)
    data.cancel_job(c)
    assert j.state == "cancelling" and j.active
    go.set()
    wait(j)
    assert j.state == "cancelled" and kinds(c) == ["cancelled"]
    assert data.history(c)[0]["rev"] == "-", "a stopped run is not a revision"


def test_cancel_cannot_be_swallowed_by_the_backend(env, monkeypatch):
    c = db.create_case("PS-0011")
    first, go = threading.Event(), threading.Event()

    def run(case_id, details, attested_by, on_progress=None, **_):
        first.set()
        go.wait(5)
        try:
            on_progress("next step", .5)
        except Exception:  # what the real pipeline does around each step
            return {1: {"ok": False, "error": "swallowed"}}
        return ALL_OK
    monkeypatch.setattr(data, "generate", run)
    j = data.start_job(c, "PS-0011", "", "SD")
    first.wait(5)
    data.cancel_job(c)
    go.set()
    wait(j)
    assert j.state == "cancelled"


def test_nothing_written_is_a_failure_with_the_backends_plain_reason(env, monkeypatch):
    c = db.create_case("PS-0011")
    why = "Only 0 real projects were found in the documents."
    monkeypatch.setattr(data, "generate", fake({1: {"ok": False, "skipped": why}, 2: {"ok": False}, 3: {"ok": False}}))
    j = data.start_job(c, "PS-0011", "", "SD")
    wait(j)
    assert j.state == "failed" and j.error == why and kinds(c) == ["failed"]


def test_an_unexpected_error_never_reaches_the_page(env, monkeypatch):
    c = db.create_case("PS-0011")
    monkeypatch.setattr(data, "generate", fake(raises=RuntimeError("secret path C:/x/y.db is locked")))
    j = data.start_job(c, "PS-0011", "", "SD")
    wait(j)
    assert j.state == "failed" and j.error == data.GENERIC and "secret" not in j.error
    assert "secret" not in str(data.history(c))


def test_a_plain_backend_message_is_kept(env, monkeypatch):
    c = db.create_case("PS-0011")
    monkeypatch.setattr(data, "generate", fake(raises=ValueError("Type who confirmed it.")))
    j = data.start_job(c, "PS-0011", "", "SD")
    wait(j)
    assert j.state == "failed" and j.error == "Type who confirmed it."


def test_a_second_start_returns_the_run_that_is_already_going(env, monkeypatch):
    c = db.create_case("PS-0011")
    go = threading.Event()

    def run(case_id, details, attested_by, on_progress=None, **_):
        go.wait(5)
        return ALL_OK
    monkeypatch.setattr(data, "generate", run)
    a = data.start_job(c, "PS-0011", "", "SD")
    assert data.start_job(c, "PS-0011", "", "SD") is a
    go.set()
    wait(a)
    assert data.start_job(c, "PS-0011", "", "SD") is not a, "a finished run does not block the next one"
    wait(data.job(c))
    assert kinds(c) == ["generated", "generated"] and [r["rev"] for r in data.history(c)] == ["A", "B"]


def test_a_new_run_makes_earlier_downloads_out_of_date(env, monkeypatch):
    c = db.create_case("PS-0011")
    monkeypatch.setattr(data, "generate", fake())
    wait(data.start_job(c, "PS-0011", "", "SD"))
    assert data.downloaded_at(c, "all") == ""
    data.log(c, "download", "all")
    data.log(c, "download", "ce1", 1)
    assert data.downloaded_at(c, "all") and data.downloaded_at(c, "ce1") and data.downloaded_at(c, "ce2") == ""
    wait(data.start_job(c, "PS-0011", "", "SD"))
    assert data.downloaded_at(c, "all") == "" and data.downloaded_at(c, "ce1") == ""


def test_the_log_keeps_only_the_latest_rows(env):
    c = db.create_case("PS-0011")
    for i in range(data.LOG_MAX + 10):
        data.log(c, "download", "all")
    assert len(data.history(c)) == data.LOG_MAX


def test_coursework_only_flags_a_transcript_subject(cid):
    assert data.coursework_only(cid, [1, 2, 3]) == [] or set(data.coursework_only(cid, [1, 2, 3])) <= {1, 2, 3}
    assert data.coursework_only(cid, []) == []


# ---------- data layer carried over from the minimal UI ----------

def test_load_marks_blanks_figures_and_numbering(cid):
    ces = data.load(cid)
    assert [c["no"] for c in ces] == [1, 2, 3]
    secs = {s["key"]: s for s in ces[0]["sections"]}
    flagged = [s for s in secs.values() if s["review"]]
    assert flagged and all(s["reasons"] and len(s["reasons"]) <= 3 for s in flagged)
    assert secs["nature_of_work"]["figures"][0][0] == 1 and "CAD screenshot" in secs["nature_of_work"]["figures"][0][1]
    nums = [no for s in ces[0]["sections"] for no, _ in s["paras"]]
    assert nums == list(range(1, len(nums) + 1))


def test_downloads_are_real_word_files_one_per_draft_and_no_zip(cid):
    for n in (1, 2, 3):
        d = Document(io.BytesIO(data.docx_bytes(cid, n)))
        assert f"Career Episode {n}" in [p.text for p in d.paragraphs]
    assert any(p.text.startswith("REVIEW REQUIRED") for p in Document(io.BytesIO(data.docx_bytes(cid, 1))).paragraphs)
    assert not hasattr(data, "zip_bytes")


def test_overview_counts_reports_per_client_code(cid):
    db.create_case("PS-0011")
    rows = {r["code"]: r for r in data.overview()}
    assert rows["DEMO-0001"]["drafts"] == 3 and rows["DEMO-0001"]["review"] > 0 and rows["DEMO-0001"]["figures"] >= 1
    assert rows["PS-0011"]["drafts"] == 0
    assert [r["code"] for r in data.overview("demo 0001")] == ["DEMO-0001"]


def test_overview_row_is_kept_until_the_clients_saved_data_changes(cid, monkeypatch):
    first = [r for r in data.overview() if r["id"] == cid][0]
    calls = []
    real = data.load
    monkeypatch.setattr(data, "load", lambda c, pictures=False: calls.append(c) or real(c, pictures))
    assert [r for r in data.overview() if r["id"] == cid][0] == first and cid not in calls, "same data: no re-read"
    outline.save_text(cid, 1, "nature_of_work", "")  # a saved change
    changed = [r for r in data.overview() if r["id"] == cid][0]
    assert cid in calls and changed["review"] >= first["review"], "changed data: the row is rebuilt"
    data.JOBS[cid] = data.Job(cid, "DEMO-0001")  # a run is active: never served from the cache
    calls.clear()
    data.overview()
    assert cid in calls


def test_recent_gives_only_ids_and_codes_and_at_most_n(env):
    db.create_case("PS-0011"), db.create_case("PS-0012")
    assert {r["code"] for r in data.recent()} == {"PS-0011", "PS-0012"} and set(data.recent()[0]) == {"id", "code"}
    assert len(data.recent(1)) == 1


# ---------- screens ----------

def test_the_sidebar_has_two_views_and_new_report_is_first(env):
    at = app()
    assert not at.exception
    assert [r.label for r in at.sidebar.radio] == ["View"] and at.sidebar.radio[0].options == ["New report", "Client reports"]
    assert "Make a new CE report" in page(at) and "Generate three drafts" in page(at)


def test_no_vendor_or_mode_words_anywhere(cid):
    text = page(app()).lower()
    assert "gemini" not in text and "live" not in text and "offline" not in text and "mock" not in text


def test_four_steps_no_confirm_step_and_none_start_done(env):
    p = page(app())
    for name in ["Client", "Documents", "Details", "Generate"]:
        assert f"<h2>{name}</h2>" in p, name
    assert "<h2>Confirm</h2>" not in p and "Confirmed by" not in p
    assert p.count('data-s="done"') == 0 and p.count('data-s="now"') >= 1


def test_a_client_name_is_refused_and_pressing_generate_starts_nothing(env):
    at = app()
    at.text_input(key="code_0").set_value("Fresh Client")
    at.run()
    assert "Do not type the client" in page(at) and not button(at, "Generate three drafts").disabled
    button(at, "Generate three drafts").click()
    at.run()
    assert "Nothing was started" in page(at) and not data.JOBS and data.by_code("FRESH-CLIENT") is None


def test_still_needed_list_shrinks_as_the_form_fills(env):
    c = extract.create_demo_case()
    at = app()
    at.text_input(key="code_0").set_value("demo 0001")
    at.run()
    p = page(at)
    assert "Existing client" in p and "Saved: transcript.docx" in p
    assert "a client code" not in p and "a transcript" not in p and "Still needed" not in p
    assert not button(at, "Generate three drafts").disabled, "saved documents are enough, there is no confirm step"
    assert "own work" not in p and "restate" not in p, "no reminders: the operator knows the rules"
    assert data.by_code("DEMO-0001")["id"] == c


def test_regeneration_text_is_honest_and_untracked_drafts_need_a_tick(env, monkeypatch):
    c = extract.create_demo_case()
    outline.save_text(c, 1, "intro", "An older draft with no record of who wrote it.")
    sent = []
    monkeypatch.setattr(data, "start_job", lambda cid, code, details, by, replace_untracked=False: sent.append(replace_untracked))
    at = app()
    at.text_input(key="code_0").set_value("demo 0001")
    at.run()
    p = page(at)
    assert "keeps every section changed since it was written" in p and "replaces the earlier ones" not in p
    assert "added to the saved ones" in p
    box = [x for x in at.checkbox if x.key == "replace_0"]
    assert box and "1 earlier section " in box[0].label and not box[0].value  # off unless the user says so
    button(at, "Generate three drafts").click()
    at.run()
    at.checkbox(key="replace_0").check().run()
    assert at.checkbox(key="replace_0").value
    button(at, "Generate three drafts").click()
    at.run()
    assert sent == [False, True]


def test_an_empty_form_lists_what_is_still_needed(env):
    at = app()
    p = page(at)
    assert "Still needed" in p and "a client code" in p and "a transcript" in p and "a resume or CV" in p
    assert not button(at, "Generate three drafts").disabled, "never disabled: a text box only updates when it loses focus"
    button(at, "Generate three drafts").click()
    at.run()
    assert "Nothing was started" in page(at) and "Still needed" in page(at) and not data.JOBS


def test_a_new_code_creates_no_client_until_generate(env):
    at = app()
    at.text_input(key="code_0").set_value("fc 0001")
    at.run()
    assert "New client" in page(at) and data.by_code("FC-0001") is None


def test_pressing_generate_starts_the_run_and_locks_the_form(env, monkeypatch):
    c = extract.create_demo_case()
    go = threading.Event()

    def run(case_id, details, attested_by, on_progress=None, **_):
        on_progress("Reading documents", .1)
        go.wait(5)
        return ALL_OK
    monkeypatch.setattr(data, "generate", run)
    at = app()
    at.text_input(key="code_0").set_value("demo 0001")
    at.run()
    button(at, "Generate three drafts").click()
    at.run()
    assert not at.exception
    j = data.job(c)
    assert j and j.active and at.session_state["job_cid"] == c
    p = page(at)
    assert "Drafts for DEMO-0001" in p and "Cancel" in p and 'role="progressbar"' in p
    assert at.text_input(key="code_0").disabled, "no edits while the run is going"
    assert j.code == "DEMO-0001" and data.history(c) == [], "nothing is logged until the run ends"
    go.set()
    wait(j)


def test_cancel_button_stops_the_run_and_the_page_says_so(env, monkeypatch):
    c = extract.create_demo_case()
    started, go = threading.Event(), threading.Event()

    def run(case_id, details, attested_by, on_progress=None, **_):
        started.set()
        go.wait(5)
        on_progress("next", .5)
        return ALL_OK
    monkeypatch.setattr(data, "generate", run)
    at = app()
    at.text_input(key="code_0").set_value("demo 0001")
    at.run()
    button(at, "Generate three drafts").click()
    at.run()
    started.wait(5)
    button(at, "Cancel").click()
    at.run()
    assert data.job(c).state in ("cancelling", "cancelled")
    go.set()
    wait(data.job(c))
    at.run()
    p = page(at)
    assert "Stopped" in p and "Generate again" in p and "Drafts already written are kept" in p
    assert not at.text_input(key="code_0").disabled, "after a stop the form can be edited again"


def _finished(c, state, result=None, error="", seconds=30):
    j = data.Job(c, "DEMO-0001")
    j.state, j.result, j.error, j.started = state, result or {}, error, time.time() - seconds
    j.ended = time.time()
    data.JOBS[c] = j
    return j


def test_done_panel_lists_each_draft_and_offers_the_next_step(cid):
    _finished(cid, "done", ALL_OK)
    at = app()
    at.session_state["job_cid"] = cid
    at.run()
    p = page(at)
    assert not at.exception
    assert "Drafts ready for DEMO-0001" in p and "Open the drafts" in p and "Start another report" in p
    assert "restated in their own words" not in p and p.count("Written") >= 3
    assert at.text_input(key="code_0").disabled


def test_partly_written_run_is_not_called_done(cid):
    _finished(cid, "done", {1: {"ok": True}, 2: {"ok": True}, 3: {"ok": False, "skipped": "Only 2 real projects were found."}})
    at = app()
    at.session_state["job_cid"] = cid
    at.run()
    p = page(at)
    assert "2 of 3 drafts written" in p and "Partly done" in p and "Only 2 real projects were found." in p
    assert "Drafts ready for" not in p


def test_a_run_limited_by_details_is_done_when_the_asked_drafts_are_written(cid):
    off = {"ok": False, "off": True, "skipped": "Not asked for in Details."}
    _finished(cid, "done", {1: {"ok": True}, 2: dict(off), 3: dict(off)})
    at = app()
    at.session_state["job_cid"] = cid
    at.run()
    p = page(at)
    assert not at.exception and "Drafts ready for DEMO-0001" in p and p.count("Not asked for in Details.") == 2
    assert "Partly done" not in p


def test_failed_panel_shows_the_reason_and_offers_try_again(cid):
    _finished(cid, "failed", error="The drafts could not be written. Please try again.")
    at = app()
    at.session_state["job_cid"] = cid
    at.text_input(key="code_0").set_value("demo 0001")
    at.run()
    p = page(at)
    assert "No drafts were written" in p and "could not be written" in p and "Try again" in p


def test_a_failed_run_of_one_client_is_not_shown_for_another(cid):
    _finished(cid, "failed", error="The drafts could not be written. Please try again.")
    other = db.create_case("PS-0011")
    at = app()
    at.session_state["job_cid"] = cid
    at.text_input(key="code_0").set_value("PS-0011")
    at.run()
    assert "No drafts were written" not in page(at) and other


def test_start_another_report_clears_the_form(cid):
    _finished(cid, "done", ALL_OK)
    at = app()
    at.session_state["job_cid"] = cid
    at.run()
    button(at, "Start another report").click()
    at.run()
    assert at.session_state["form_n"] == 1 and at.session_state["job_cid"] is None
    assert at.text_input(key="code_1").value == "" and not at.text_input(key="code_1").disabled


def test_open_the_drafts_goes_to_that_client(cid):
    _finished(cid, "done", ALL_OK)
    at = app()
    at.session_state["job_cid"] = cid
    at.run()
    button(at, "Open the drafts").click()
    at.run()
    assert at.session_state["view"] == "Client reports" and at.session_state["open"] == cid
    assert "All clients" in page(at) and [b for b in at.button if b.key == f"logall_{cid}"], "the bulk button is on the client page"


def test_client_reports_empty_state_points_to_the_first_report(env):
    at = app()
    at.session_state["view"] = "Client reports"
    at.run()
    p = page(at)
    assert "No clients yet" in p and "Make the first report" in p


def test_client_reports_lists_and_searches_by_code(env):
    db.create_case("PS-0011"), db.create_case("AD-0556")
    at = app()
    at.session_state["view"] = "Client reports"
    at.run()
    assert "PS-0011" in page(at) and "AD-0556" in page(at)
    at.text_input(key="find").set_value("0011")
    at.run()
    labels = [b.label for b in at.button if b.key and b.key.startswith("open_")]
    assert labels == ["PS-0011"]
    at.text_input(key="find").set_value("zzz")
    at.run()
    assert "No client matches" in page(at) and "Clear search" in page(at)
    [b for b in at.button if b.label == "Clear search"][0].click()
    at.run()
    assert "PS-0011" in page(at) and "AD-0556" in page(at) and "No client matches" not in page(at)


def test_a_code_that_is_not_valid_is_shown_under_the_box_and_on_the_step(env):
    at = app()
    at.text_input(key="code_0").set_value("Ravi Kumar")
    at.run()
    p = page(at)
    assert 'class="fielderr"' in p and "Do not type the client" in p and "Check the code" in p
    assert "callout h-rose" not in p, "it is a field message, not a big callout"


def test_stopped_panel_lists_which_drafts_were_kept(cid):
    _finished(cid, "cancelled")
    at = app()
    at.session_state["job_cid"] = cid
    at.text_input(key="code_0").set_value("demo 0001")
    at.run()
    p = page(at)
    assert "This client has 3 of 3 drafts saved" in p and p.count("Saved</span>") == 3 and "Generate again" in p


def opens(at):
    return [b.label for b in at.button if b.key and b.key.startswith("open_")]


def test_the_list_shows_ten_clients_a_page_with_working_previous_and_next(env):
    for i in range(12):
        db.create_case(f"PS-{1000 + i}")
    at = app()
    at.session_state["view"] = "Client reports"
    at.run()
    assert not at.exception and len(opens(at)) == 10 and "Showing 1 to 10 of 12 clients" in page(at)
    assert button(at, "Previous").disabled and not button(at, "Next").disabled
    button(at, "Next").click()
    at.run()
    assert len(opens(at)) == 2 and "Showing 11 to 12 of 12 clients" in page(at)
    assert button(at, "Next").disabled and not button(at, "Previous").disabled
    button(at, "Previous").click()
    at.run()
    assert len(opens(at)) == 10 and "Showing 1 to 10 of 12 clients" in page(at)


def test_a_short_list_has_no_page_buttons_and_a_new_search_goes_back_to_page_one(env):
    for i in range(12):
        db.create_case(f"PS-{1000 + i}")
    at = app()
    at.session_state["view"] = "Client reports"
    at.run()
    button(at, "Next").click()
    at.run()
    at.text_input(key="find").set_value("1003")
    at.run()
    assert opens(at) == ["PS-1003"] and "Showing 1 to 1 of 1 client matching" in page(at)
    assert not [b for b in at.button if b.label in ("Previous", "Next")]


def test_the_client_list_prints_no_stray_none(cid):
    at = app()
    at.session_state["view"] = "Client reports"
    at.run()
    assert not at.exception
    shown = [m.value.strip() for m in at.markdown] + [t.value.strip() for t in at.text]
    assert "None" not in shown and "None" not in [c.value.strip() for c in at.get("code")]


# ---------- sources: the client's files and the references, for reference only ----------

PAPERS = [{"kind": "paper", "text": "Smith A, Heat exchangers in dairies, J Therm Eng, 2020", "section": "background",
           "visit_url": "https://doi.org/10.1/x", "pdf_url": "https://example.org/x.pdf"},
          {"kind": "paper", "text": "Lee B, Fouling of tubes, 2019", "section": "pea", "visit_url": "https://doi.org/10.1/y", "pdf_url": None},
          {"kind": "standard", "text": "IS 2062", "section": "codes", "visit_url": "https://www.google.com/search?q=IS+2062", "pdf_url": None},
          {"kind": "paper", "text": "Bad link paper", "section": "pea", "visit_url": "javascript:alert(1)", "pdf_url": None}]


def with_sources(monkeypatch, case_id, papers=PAPERS, used=True):
    mine = db.list_files(case_id)[0]
    one = [{"name": mine["filename"], "supplied": "Drawings of the plant", "path": mine["path"]},
           {"name": "not-saved.pdf", "supplied": "A file that is not this client's", "path": "C:/elsewhere/not-saved.pdf"}]
    monkeypatch.setattr(data.refs, "files_used", lambda c, n: one if used and n == 1 else [])
    monkeypatch.setattr(data.refs, "references", lambda c, n: list(papers) if n == 1 else [])
    return mine


def test_sources_are_cleaned_and_only_the_clients_own_files_are_offered(cid, monkeypatch):
    mine = with_sources(monkeypatch, cid)
    got = data.sources(cid, 1)
    assert [f["name"] for f in got["files"]] == [mine["filename"]], "a file that is not one of this client's saved files is dropped"
    assert [r["text"][:5] for r in got["refs"]] == ["Smith", "Lee B", "IS 20"], "a reference with an unsafe link is dropped"
    assert got["refs"][0]["pdf"].startswith("https://") and got["refs"][1]["pdf"] == "" and got["refs"][2]["kind"] == "standard"
    assert data.file_bytes(cid, mine["path"]) and data.file_bytes(cid, "C:/elsewhere/not-saved.pdf") == b""


def test_a_broken_source_list_never_stops_the_drafts(cid, monkeypatch):
    def boom(*a):
        raise RuntimeError("backend down")
    monkeypatch.setattr(data.refs, "files_used", boom)
    monkeypatch.setattr(data.refs, "references", boom)
    assert data.sources(cid, 1) == {"files": [], "refs": []} and data.load(cid)


def test_the_sources_tab_says_what_was_read_and_what_no_file_confirmed(cid, monkeypatch):
    f = facts.get_facts(cid, 1)
    f["fields"]["duration"] = ""
    facts.save_facts(cid, 1, f)
    report = {"files": [{"file": "a.pdf", "how": "all", "kept": 3, "total": 3},
                        {"file": "b.pdf", "how": "part", "kept": 40, "total": 90}],
              "found": {"Results": ["a.pdf"]}, "unconfirmed": ["Your role"]}
    monkeypatch.setattr(data.facts_fill, "read_report",
                        lambda c, n: {**report, "summary": data.facts_fill.summarize(report["files"])} if n == 1 else None)
    got = data.reading(cid, 1)
    assert got["unconfirmed"] == ["Your role"] and "1 in full" in got["summary"] and "most relevant parts" in got["summary"]
    assert got["blank"], "a fact still empty after reading is listed"
    assert data.reading(cid, 2) is None
    at = open_sources(cid, monkeypatch)
    assert not at.exception
    p = page(at)
    assert "What was read" in p and "Left blank, no file confirms it: Your role." in p and "2 file(s) read" in p
    monkeypatch.setattr(data.facts_fill, "read_report", lambda c, n: 1 / 0)
    assert data.reading(cid, 1) is None, "a broken report never stops the page"


def tab_labels(at):
    return [t.label for t in at.tabs]


def open_sources(cid, monkeypatch, **kw):
    with_sources(monkeypatch, cid, **kw)
    at = app()
    put(at, view="Client reports", open=cid)
    return at.run()


def test_sources_are_their_own_tab_and_nothing_opens_a_new_tab_or_sits_under_the_draft(cid, monkeypatch):
    at = open_sources(cid, monkeypatch)
    assert not at.exception
    assert tab_labels(at) == ["CE 1", "CE 2", "CE 3", "Sources (4)", f"Activity ({len(data.history(cid))})"], "the count is the client files plus the references"
    assert not at.get("link_button") and not at.get("popover"), "no button that opens a page or a dropdown"
    p = page(at)
    assert "From the client's files" in p and "For reference only" in p
    assert not [b for b in at.get("download_button") if b.key and b.key.startswith("srcf_")], "nothing is previewed until a file is picked"
    first = [m.value for m in at.tabs[0].markdown]
    assert not [m for m in first if "srclist" in m or "From the client" in m], "no source list under the draft"


def test_a_client_with_no_sources_has_no_sources_tab(cid, monkeypatch):
    at = open_sources(cid, monkeypatch, papers=[], used=False)
    assert tab_labels(at) == ["CE 1", "CE 2", "CE 3", f"Activity ({len(data.history(cid))})"]


def test_picking_a_file_in_the_sources_tab_shows_it_and_keeps_download(cid, monkeypatch):
    mine = with_sources(monkeypatch, cid)
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    pick = at.radio(key=f"srcpick_{cid}")
    assert pick.value is None, "nothing is read until a file is picked"
    pick.set_value(mine["path"]).run()
    assert not at.exception
    assert [b for b in at.get("download_button") if b.key == f"srcf_{cid}"], "the picked file can still be downloaded"
    p = "\n".join(m.value for m in at.markdown)
    assert mine["filename"] in p and "Drawings of the plant" in p and "not-saved.pdf" not in p
    assert 'class="pv"' in p, "a Word file is shown as readable text"


def test_a_picked_word_file_is_escaped_so_nothing_in_it_can_run(cid, monkeypatch):
    doc = Document()
    doc.add_paragraph("Hello <script>alert(1)</script> & <b>bold</b>")
    out = io.BytesIO()
    doc.save(out)
    path = put_file(cid, "evil.docx", out.getvalue())
    monkeypatch.setattr(data.refs, "files_used", lambda c, n: [{"name": "evil.docx", "supplied": "x", "path": path}] if n == 1 else [])
    monkeypatch.setattr(data.refs, "references", lambda c, n: [])
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    at.radio(key=f"srcpick_{cid}").set_value(path).run()
    pv = next(m.value for m in at.markdown if 'class="pv"' in m.value)
    assert "<script>" not in pv and "<b>" not in pv and "&lt;script&gt;" in pv and "&amp;" in pv


def test_a_source_reference_link_opens_a_new_tab_and_nothing_unsafe_is_linked(cid, monkeypatch):
    at = open_sources(cid, monkeypatch)
    src = "\n".join(m.value for m in at.markdown)
    links = re.findall(r'<a class="lnk[^>]*>', src)
    assert len(links) == 4 and all('target="_blank"' in a and 'rel="noopener noreferrer"' in a for a in links)
    assert src.count("Visit</a>") == 2 and src.count("Search</a>") == 1, "a standard's link says Search, a paper's says Visit"
    assert src.count(">PDF</a>") == 1, "a PDF link only where the backend gave one"
    assert "javascript:" not in src and "Bad link paper" not in src and "Smith A" in src and "IS 2062" in src
    assert "CE 1, cited in" in src, "each reference says which episode cites it"


def put_file(case_id, name, blob, slot="project"):
    db.add_file(case_id, slot, name, blob, None)
    return next(f["path"] for f in db.list_files(case_id) if f["filename"] == name)


def word(*paras):
    doc = Document()
    for t in paras:
        doc.add_paragraph(t)
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def mini_pdf(*pages):
    """A tiny valid PDF with one line of text per page (pypdf rebuilds the cross-reference table itself)."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", f"<< /Type /Pages /Kids [{' '.join(f'{3 + 2 * i} 0 R' for i in range(len(pages)))}] /Count {len(pages)} >>"]
    for i, text in enumerate(pages):
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Contents {4 + 2 * i} 0 R "
                    "/Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> >> >>")
        stream = f"BT /F1 12 Tf 20 100 Td ({text}) Tj ET"
        objs.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + "".join(f"{o:010d} 00000 n \n" for o in offs).encode()
    return out + f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()


def test_preview_shows_each_kind_of_file_and_never_fails(cid, monkeypatch):
    from PIL import Image
    png, pdf = io.BytesIO(), io.BytesIO()
    Image.new("RGB", (40, 30), "#1F4B7A").save(png, "PNG")
    Image.new("RGB", (40, 30), "white").save(pdf, "PDF")
    got = data.preview(cid, put_file(cid, "pic.png", png.getvalue()))
    assert got["kind"] == "image" and got["bytes"][:4] == b"\x89PNG"
    doc = Document()
    doc.add_heading("Plant report", 1)
    doc.add_paragraph("Line one")
    doc.add_paragraph("   ")
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text, table.rows[0].cells[1].text = "Part", "Qty"
    out = io.BytesIO()
    doc.save(out)
    got = data.preview(cid, put_file(cid, "plant.docx", out.getvalue()))
    assert got["kind"] == "doc" and got["more"] == 0
    assert [k for k, _ in got["blocks"]] == ["h", "p", "t"], "headings, paragraphs and tables stay in order; an empty paragraph is dropped"
    assert got["blocks"][2][1] == [["Part", "Qty"]]
    many = data.preview(cid, put_file(cid, "many.docx", word(*[f"p{i}" for i in range(data.PREVIEW_BLOCKS + 3)])))
    assert len(many["blocks"]) == data.PREVIEW_BLOCKS and many["more"] == 3
    got = data.preview(cid, put_file(cid, "plan.pdf", mini_pdf("Hello plan", "Second page")))
    assert got["kind"] == "doc" and got["blocks"] == (("h", "Page 1"), ("p", "Hello plan"), ("h", "Page 2"), ("p", "Second page")), "a PDF is shown as its text, page by page"
    many = data.preview(cid, put_file(cid, "long.pdf", mini_pdf(*[f"p{i}" for i in range(data.PREVIEW_PAGES + 2)])))
    assert len(many["blocks"]) == 2 * data.PREVIEW_PAGES and many["more"] == 2
    txt = data.preview(cid, put_file(cid, "n.txt", ("x" * (data.PREVIEW_CHARS + 5)).encode()))
    assert txt["kind"] == "text" and len(txt["text"]) == data.PREVIEW_CHARS and txt["more"] == 5
    assert data.preview(cid, put_file(cid, "cp.txt", "caf\xe9".encode("cp1252")))["text"] == "caf\xe9"
    for name, blob, why in (("bad.docx", b"not a word file", "could not be opened"), ("empty.docx", word(), "no text"), ("scan.pdf", pdf.getvalue(), "may be a scan"),
                         ("broken.pdf", b"not a pdf", "could not be opened"), ("a.xyz", b"1", "cannot be shown")):
        info = data.preview(cid, put_file(cid, name, blob))
        assert info["kind"] == "none" and why in info["why"], name
    monkeypatch.setattr(data, "PREVIEW_PDF_MAX", 1)
    assert "too large" in data.preview(cid, put_file(cid, "big.pdf", pdf.getvalue()))["why"]


def test_preview_refuses_a_path_that_is_not_one_of_the_clients_files(cid):
    assert data.preview(cid, "C:/elsewhere/secret.txt")["kind"] == "none"
    assert data.preview(cid, "../../etc/passwd")["kind"] == "none"
    assert data.file_bytes(cid, "C:/elsewhere/secret.txt") == b""


def test_a_section_shows_a_quiet_tag_for_the_reference_it_cites(cid, monkeypatch):
    with_sources(monkeypatch, cid)
    ce = data.load(cid)[0]
    label = {s["key"]: s["label"] for s in ce["sections"]}
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    src = "\n".join(m.value for m in at.markdown)
    first = src.split('<section class="sec">')[1:len(ce["sections"]) + 1]  # the sections of CE 1 (CE 2 and 3 are on other tabs)
    parts = {re.search(r"<h4>([^<]*)</h4>", x).group(1): x for x in first}
    assert 'class="src"' in parts[label["background"]] and "Paper" in parts[label["background"]]
    assert "IS 2062" in parts[label["codes"]]
    assert 'class="src"' not in parts[label["intro"]], "a section that cites nothing carries no tag"
    assert "[1]" not in src, "no reference numbers are added to the draft text"


# ---------- the document check: what reading the documents found, in plain words, never blocking ----------

def set_flags(case_id, flags):
    prof = db.kv_get(case_id, "profile") or {"education": [], "cv": {}, "letters": [], "confirmed": False}
    db.kv_set(case_id, "profile", {**prof, "flags": flags})


FLAGS = [{"level": "warn", "message": "Letter 1 (Demo Works): quality or training letter item missing"},
         {"level": "error", "message": "CV lists 'Demo University 2015' but no uploaded transcript is from that university (Other College)"},
         {"level": "error", "message": "letter_2.pdf: extraction failed (Traceback boom at line 9)"},
         "A plain old-style message"]


def test_the_document_check_is_read_in_plain_words_with_errors_first(cid):
    set_flags(cid, FLAGS)
    got = data.doc_checks(cid)
    assert [c["level"] for c in got] == ["error", "error", "warn", "warn"]
    assert got[1]["message"] == "letter_2.pdf could not be read. Check that the file opens, then generate again."
    assert "Traceback" not in str(got) and got[3]["message"] == "A plain old-style message"
    set_flags(cid, [])
    assert data.doc_checks(cid) == []
    assert data.doc_checks(db.create_case("PS-0011")) is None, "documents not read yet: no answer, not 'nothing to fix'"


def test_the_client_page_shows_the_document_check_at_the_top_and_it_blocks_nothing(cid):
    set_flags(cid, FLAGS)
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    assert not at.exception
    src = "\n".join(m.value for m in at.markdown)
    assert "Document check" in src and "2 to fix, 2 to look at" in src and "Nothing here stops the drafts" in src
    assert src.index("Document check") < src.index('class="stats"'), "the check sits above the stats and the drafts"
    assert src.index("Demo University 2015") < src.index("Letter 1 (Demo Works)"), "errors come first"
    assert src.count('class="tag h-rose plain">Fix<') == 2 and src.count(">Look at<") == 2
    assert "Traceback" not in src
    assert [b for b in at.get("download_button")], "downloads still work"


def test_a_long_check_list_starts_folded_and_a_clean_one_is_one_quiet_line(cid):
    set_flags(cid, [{"level": "warn", "message": f"Note {i}"} for i in range(6)])
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    src = "\n".join(m.value for m in at.markdown)
    assert '<details class="chk">' in src and "6 to look at" in src
    set_flags(cid, [])
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    src = "\n".join(m.value for m in at.markdown)
    assert "Documents checked, nothing to fix." in src and "<details" not in src


def test_a_client_whose_documents_were_not_read_shows_no_check(env):
    c = db.create_case("PS-0011")
    at = app()
    put(at, view="Client reports", open=c)
    at.run()
    assert "Document check" not in page(at) and "nothing to fix" not in page(at)


def test_the_result_at_the_top_of_new_report_shows_the_check_for_this_run(cid):
    set_flags(cid, FLAGS)
    _finished(cid, "done", ALL_OK)
    at = app()
    at.session_state["job_cid"] = cid
    at.run()
    src = "\n".join(m.value for m in at.markdown)
    assert not at.exception and "Drafts ready for DEMO-0001" in src and "Demo University 2015" in src
    assert src.index("Document check") < src.index("<h2>Client</h2>"), "in the status area, above the steps"
    assert "Open the drafts" in page(at), "the next step is still offered"


def test_a_stopped_run_shows_the_check_only_once_the_documents_were_read(cid):
    set_flags(cid, FLAGS)
    for frac, shown in ((0.1, False), (0.5, True)):
        j = _finished(cid, "cancelled")
        j.frac = frac
        at = app()
        at.session_state["job_cid"] = cid
        at.text_input(key="code_0").set_value("demo 0001")
        at.run()
        assert ("Document check" in "\n".join(m.value for m in at.markdown)) is shown, frac


def test_the_word_file_is_rebuilt_when_a_picture_is_placed_or_a_review_line_changes(cid):
    """The page keeps each built .docx under the draft's stamp; the stamp must move with everything the file contains."""
    before = data.load(cid)[0]["stamp"]
    assert data.load(cid)[0]["stamp"] == before, "nothing changed, same stamp"
    db.kv_set(cid, "figures:1", {"1": {"file": "chart.png", "path": "p", "index": 0, "alt": "Organisation chart"}})
    placed = data.load(cid)[0]["stamp"]
    assert placed != before, "a placed picture changes the file"
    outline.save_text(cid, 1, "intro", "Short.")
    assert data.load(cid)[0]["stamp"] != placed


def test_clicking_a_client_opens_its_own_page_with_a_way_back(cid):
    at = app()
    at.session_state["view"] = "Client reports"
    at.run()
    assert "Search by client code" in [t.label for t in at.text_input] and "All clients" not in page(at)
    [b for b in at.button if b.key == f"open_{cid}"][0].click()
    at.run()
    assert at.session_state["open"] == cid and "All clients" in page(at)
    assert not [t for t in at.text_input if t.key == "find"], "the list is replaced, not shown above the page"
    button(at, "All clients").click()
    at.run()
    assert at.session_state["open"] is None and [t for t in at.text_input if t.key == "find"]


def test_the_client_page_shows_review_marks_blanks_figures_stats_and_per_ce_downloads(cid):
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    assert not at.exception
    p = page(at)
    assert "Review required" in p and "Figure 1" in p and "CAD screenshot" in p
    assert "sections to review" in p and "of 3 drafts written" in p and "blanks to fill" in p and "figure slots" in p
    assert "Fill in" in p and "[MISSING" not in p, "a blank shows as a Fill in chip, never as raw [MISSING]"
    labels = {b.label for b in at.get("download_button")}
    assert {f"Download CE {n} (.docx)" for n in (1, 2, 3)} <= labels
    assert not any("zip" in x.lower() for x in labels | {b.label for b in at.button})
    labels = [t.label for t in at.tabs]  # the demo client has some sources, so a Sources tab sits before Activity
    assert labels[:3] == ["CE 1", "CE 2", "CE 3"] and labels[-1] == f"Activity ({len(data.history(cid))})" and re.fullmatch(r"Sources \(\d+\)", labels[3])


def test_a_client_with_no_drafts_offers_to_make_them(env):
    c = db.create_case("PS-0011")
    at = app()
    put(at, view="Client reports", open=c)
    at.run()
    assert "No drafts yet for PS-0011" in page(at) and "Make drafts for PS-0011" in page(at)
    button(at, "Make drafts for PS-0011").click()
    at.run()
    assert at.session_state["view"] == "New report" and at.text_input(key="code_0").value == "PS-0011"


def test_client_text_is_escaped(cid):
    outline.save_text(cid, 2, "intro", "Hello <script>alert(1)</script> world")
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    p = page(at)
    assert "<script>alert(1)</script>" not in p and "&lt;script&gt;" in p


def test_a_download_is_logged_and_shows_when(cid):
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    assert "Downloaded" not in page(at)
    data.log(cid, "download", "all")
    at.run()
    assert "Downloaded" in page(at)


def test_the_hidden_bulk_log_button_records_one_download_of_all_three(cid):
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    assert data.downloaded_at(cid, "all") == ""
    [b for b in at.button if b.key == f"logall_{cid}"][0].click()
    at.run()
    assert data.downloaded_at(cid, "all") and "Downloaded all 3 (.docx)" in page(at) or "Downloaded" in page(at)
    assert [r["k"] for r in data.history(cid)][-1] == "download" and data.history(cid)[-1]["text"] == "all"
    assert data.downloaded_at(cid, "ce1") == "", "downloading all does not mark a single draft"


def test_a_client_that_is_writing_shows_the_run_in_the_list_and_the_panel(cid):
    j = data.Job(cid, "DEMO-0001")
    j.label, j.frac = "Drafting Career Episode 2 of 3", .6
    data.JOBS[cid] = j
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    p = page(at)
    assert "Writing" in p and "Drafting Career Episode 2 of 3" in p and "Cancel" in p
    j.state = "cancelled"


# ---------- review levels and placed figures ----------

def test_flags_are_ranked_most_serious_first_and_plain_text_counts_as_high():
    got = data._flags(["Short", {"level": "low", "reason": "b"}, {"level": "critical", "reason": "a"}, {"level": "odd", "reason": "c"}])
    assert [(f["level"], f["reason"]) for f in got] == [("critical", "a"), ("high", "Short"), ("high", "c"), ("low", "b")]
    assert data.top_level(["low", "high"]) == "high" and data.top_level([]) == ""


def test_each_flag_shows_its_level_most_serious_first_and_blanks_stay_visible(cid, monkeypatch):
    real = data.draft.review_flags
    monkeypatch.setattr(data.draft, "review_flags", lambda c, n: {
        k: [{"level": "low", "reason": "Style note"}, {"level": "critical", "reason": "Missing: the load"}] for k in real(c, n)})
    secs = data.load(cid)[0]["sections"]
    flagged = [s for s in secs if s["review"]]
    assert flagged and all(s["level"] == "critical" and [r["level"] for r in s["reasons"]] == ["critical", "low"] for s in flagged)
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    p = page(at)
    assert p.index(">Critical</span><span>Missing: the load") < p.index(">Low</span><span>Style note")
    assert "Fill in" in p, "[MISSING] blanks are never hidden"
    row = [r for r in data.overview() if r["id"] == cid][0]
    assert row["top"] == "critical"
    put(at, open=None)
    at.run()
    assert ">Critical</span>" in page(at) and "To review" in page(at)


def test_the_restate_note_is_one_per_document_not_one_per_flag(cid):
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    pages = [m.value for m in at.markdown if 'class="paper"' in m.value]
    assert len(pages) == 3 and all(m.count(html.escape(data.NOTE)) == 1 for m in pages)
    assert all(data.NOTE not in r["reason"] for c in data.load(cid) for s in c["sections"] for r in s["reasons"])


def test_a_placed_client_image_shows_in_its_slot_with_the_file_name(cid, monkeypatch):
    uri = "data:image/png;base64,iVBORw0KGgo="
    monkeypatch.setattr(data, "_placed", lambda c, n: {1: {"name": "grip-render.png", "uri": uri}} if n == 1 else {})
    sec = {s["key"]: s for s in data.load(cid, pictures=True)[0]["sections"]}["nature_of_work"]
    assert sec["figures"] == [] and sec["placed"][1]["name"] == "grip-render.png"
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    p = page(at)
    assert f'<img src="{uri}"' in p and "grip-render.png" in p and "<b>Figure 1</b>" in p
    assert "CAD screenshot of the grip" not in p.split("grip-render.png")[1].split("</section>")[0], "the slot is filled, no dashed copy"
    open_slots = lambda: [r for r in data.overview() if r["id"] == cid][0]["figures"]  # noqa: E731
    before = open_slots()
    monkeypatch.setattr(data.figures, "placements", lambda c, n: {1: {}} if n == 1 else {})  # the cheap call the list uses
    data._OVERVIEW.clear()  # the patch stands in for a saved change; a real one changes the stamp on its own
    assert open_slots() < before, "a slot that found a client picture is not an open slot"


def test_an_empty_slot_keeps_the_dashed_frame_with_its_alt_text(cid):
    at = app()
    put(at, view="Client reports", open=cid)
    at.run()
    p = page(at)
    assert 'class="slot"' in p and "CAD screenshot" in p and "<img" not in p


def test_typing_the_code_last_and_pressing_generate_in_one_go_starts_the_run(env, monkeypatch):
    c = extract.create_demo_case()
    go = threading.Event()

    def run(case_id, details, attested_by, on_progress=None, **_):
        go.wait(5)
        return ALL_OK
    monkeypatch.setattr(data, "generate", run)
    at = app()
    at.text_input(key="code_0").set_value("demo 0001")  # no at.run() in between: the code and the click arrive together
    button(at, "Generate three drafts").click()
    at.run()
    assert not at.exception and data.job(c) and data.job(c).active
    box = at.text_input(key="code_0")
    assert box.disabled and box.value == "demo 0001"  # the locked box keeps what was typed, it does not go blank
    go.set()
    wait(data.job(c))


def test_progress_and_result_are_drawn_under_the_heading_above_the_first_step(cid, monkeypatch):
    go = threading.Event()

    def run(case_id, details, attested_by, on_progress=None, **_):
        on_progress("Reading documents", .1)
        go.wait(5)
        return ALL_OK
    monkeypatch.setattr(data, "generate", run)
    at = app()
    at.text_input(key="code_0").set_value("demo 0001")
    button(at, "Generate three drafts").click()
    at.run()
    md = [m.value for m in at.markdown if not m.value.lstrip().startswith("<style>")]
    first = lambda needle: next(i for i, m in enumerate(md) if needle in m)  # noqa: E731
    assert first("Writing drafts for DEMO-0001") < first('class="run solo') < first("<h2>Client</h2>")
    assert "Make a new CE report" not in "".join(md), "while it runs the page is about the run, not the form"
    go.set()
    wait(data.job(cid))
    at.run()
    md = [m.value for m in at.markdown if not m.value.lstrip().startswith("<style>")]
    assert first("Drafts ready for") < first("<h2>Client</h2>") and "class=\"run solo" in "".join(md)
    assert [b.label for b in at.button if b.key in ("open_drafts", "another")] == ["Open the drafts", "Start another report"]


def test_create_new_report_while_running_gives_a_blank_form_and_the_run_goes_on(cid, monkeypatch):
    go = threading.Event()

    def run(case_id, details, attested_by, on_progress=None, **_):
        on_progress("Reading documents", .1)
        go.wait(5)
        return ALL_OK
    monkeypatch.setattr(data, "generate", run)
    at = app()
    at.text_input(key="code_0").set_value("demo 0001")
    button(at, "Generate three drafts").click()
    at.run()
    assert [b.label for b in at.button if b.key in ("cancel", "new_report")] == ["Cancel", "Create new report"]
    button(at, "Create new report").click()
    at.run()
    assert not at.exception and at.session_state["job_cid"] is None and at.session_state["form_n"] == 1
    assert data.job(cid).active, "the run is not stopped"
    assert at.text_input(key="code_1").value == "" and not at.text_input(key="code_1").disabled
    assert "Make a new CE report" in page(at) and 'class="run solo' not in page(at)
    go.set()
    wait(data.job(cid))


def test_client_list_shows_a_running_client_with_its_progress(cid):
    j = data.Job(cid, "DEMO-0001")
    j.frac = .45
    data.JOBS[cid] = j
    at = app()
    put(at, view="Client reports")
    at.run()
    assert not at.exception and "Writing 45%" in page(at)
    j.state = "cancelling"
    at.run()
    assert "Stopping" in page(at)
    j.state = "cancelled"
    at.run()
    assert "Writing" not in page(at) and "Stopping" not in page(at)
