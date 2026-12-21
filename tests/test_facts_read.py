"""Fact Sheet reading: the whole case is read, long files keep their relevant parts, every fact needs a quote that is
in the client's files, and what was read is reported. Temp DB, offline mock, synthetic fake client only."""
import pytest

from core import db, facts, facts_fill, projects


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()
    return db.create_case("TS-0001")


def _project(cid, title, file_id=None, ce_no=None):
    p = projects.add_manual_candidate(cid, title, "told by client", "client said so", "own_file", file_id=file_id)
    if ce_no:
        projects.assign(cid, {ce_no: p["id"]})
    return p


# ---- pure pieces -------------------------------------------------------------------------------

def test_passages_keep_every_word_and_respect_the_size():
    text = "\n\n".join(f"Paragraph {i} " + "word " * 40 for i in range(30)) + "\n\n" + "long " * 600
    ps = facts_fill.passages(text, 300)
    assert all(len(p) <= 300 for p in ps)
    assert "".join(text.split()) == "".join("".join(ps).split())


def test_pick_keeps_all_when_it_fits_and_the_relevant_end_when_it_does_not():
    ps = [f"cover page of the report"] + [f"filler text about nothing {i} " * 5 for i in range(1, 9)] \
        + ["Conclusion: the stress stayed below yield, checked to IS 1608."]
    assert facts_fill.pick([(0, ps)], set(), budget=10**6) == [set(range(len(ps)))]
    budget = len(ps[0]) + len(ps[-1]) + len(ps[1]) + 5
    kept = facts_fill.pick([(0, ps)], {"stress"}, budget=budget)[0]
    assert 0 in kept and len(ps) - 1 in kept  # title part and the late conclusion both stay
    assert sum(len(ps[i]) for i in kept) <= budget


def test_verify_keeps_only_what_a_quote_in_the_files_confirms():
    texts = {"report.txt": "Results: stress was 120 MPa.\nStandards: IS 1608"}
    got = {"results": ["Stress was 120 MPa"], "standards": ["IS 1608", "ISO 6892"], "role": "Lead designer",
           "duration": "6 months", "tools": ["CAD"]}
    quotes = [{"field": "results", "quote": "stress was 120 mpa"}, {"field": "standards", "quote": "Standards: IS 1608"},
              {"field": "role", "quote": "Lead designer of the whole plant"},  # not in the file
              {"field": "duration", "quote": "x"}]  # too short to count
    kept, found, bad = facts_fill.verify(got, quotes, texts)
    assert kept["results"] == ["Stress was 120 MPa"] and found["results"] == ["report.txt"]
    assert kept["standards"] == ["IS 1608"]  # 6892 is in no quote, so ISO 6892 is dropped
    assert not kept["role"] and not kept["duration"] and not kept["tools"]
    assert set(bad) == {"standards", "role", "duration", "tools"}


def test_verify_drops_a_number_the_quote_does_not_hold():
    texts = {"a.txt": "The shaft was 40 mm wide."}
    kept, _, bad = facts_fill.verify({"parameters": ["Shaft 40 mm", "Shaft 55 mm"]},
                                     [{"field": "parameters", "quote": "The shaft was 40 mm wide."}], texts)
    assert kept["parameters"] == ["Shaft 40 mm"] and bad == ["parameters"]


def test_solo_and_team_are_backed_by_the_clients_own_words_for_it():
    # "solo" is a label the model picks: the report says "individual project", never the word solo
    texts = {"r.txt": "This was my own individual project for the elective. The three of us worked as a team."}
    q = lambda f, t: [{"field": f, "quote": t}]
    kept, _, bad = facts_fill.verify({"team": "solo"}, q("team", "This was my own individual project"), texts)
    assert kept["team"] == "solo" and not bad
    kept, _, bad = facts_fill.verify({"team": "solo"}, q("team", "The three of us worked as a team"), texts)
    assert kept["team"] == "" and bad == ["team"]  # a team quote does not back solo
    kept, _, bad = facts_fill.verify({"team": "team"}, q("team", "The three of us worked as a team"), texts)
    assert kept["team"] == "team" and not bad


def test_verify_with_a_scanned_file_keeps_and_marks_what_it_cannot_check():
    kept, found, bad = facts_fill.verify({"role": "Designer"}, [], {}, unchecked=True)
    assert kept["role"] == "Designer" and found["role"] == ["scanned file (not checked)"] and not bad


# ---- whole run ---------------------------------------------------------------------------------

def test_fill_reads_every_file_and_a_long_file_keeps_its_end(cid, monkeypatch):
    monkeypatch.setattr(facts_fill, "BUDGET", 3000)
    monkeypatch.setattr(facts_fill, "PASSAGE", 400)
    body = "\n\n".join(f"Chapter {i}: general text about pumps and nothing else here. " * 6 for i in range(40))
    report = db.add_file(cid, "project", "pump_report.txt", ("Title: Pump design\n\n" + body
                                                             + "\n\nResults: head of 30 m reached").encode())
    db.add_file(cid, "letter", "letter.txt", b"Organisation: Sample Works Ltd\nLocation: Sample City")
    other = db.add_file(cid, "project", "other_project.txt", b"Role: Welder on the other project")
    _project(cid, "Pump design", report["id"], ce_no=1)
    _project(cid, "Other project", other["id"])
    out = facts_fill.fill_facts(cid, 1, "")
    fl = facts.get_facts(cid, 1)["fields"]
    assert fl["results"] == ["head of 30 m reached"]  # from the end of a file much longer than the budget
    assert fl["organisation"] == "Sample Works Ltd" and fl["location"] == "Sample City"  # from the letter
    assert fl["role"] == ""  # the other candidate's file is never read
    rep = facts_fill.read_report(cid, 1)
    how = {r["file"]: r["how"] for r in rep["files"]}
    assert how == {"pump_report.txt": "part", "letter.txt": "all"}
    assert rep["found"]["Results"] == ["pump_report.txt"] and "part" in rep["summary"]
    assert out["unconfirmed"] == []


def test_a_fact_with_no_quote_in_the_files_stays_missing_and_is_reported(cid, monkeypatch):
    f = db.add_file(cid, "project", "notes.txt", b"We designed a pump for the dairy.")
    _project(cid, "Pump", f["id"], ce_no=1)
    made_up = {"role": "Chief engineer", "quotes": [{"field": "role", "quote": "I was the chief engineer"}]}
    monkeypatch.setattr(facts_fill.llm, "call", lambda *a, **k: made_up)
    out = facts_fill.fill_facts(cid, 1, "")
    assert facts.get_facts(cid, 1)["fields"]["role"] == ""
    assert out["unconfirmed"] == ["Your role"] and facts_fill.read_report(cid, 1)["unconfirmed"] == ["Your role"]


def test_unreadable_and_extra_scanned_files_are_reported_not_skipped_silently(cid, monkeypatch):
    f = db.add_file(cid, "project", "notes.txt", b"Role: Designer")
    db.add_file(cid, "project", "table.xlsx", b"PK fake")
    _project(cid, "Pump", f["id"], ce_no=1)
    facts_fill.fill_facts(cid, 1, "")
    how = {r["file"]: r["how"] for r in facts_fill.read_report(cid, 1)["files"]}
    assert how == {"notes.txt": "all", "table.xlsx": "unread"}
    assert "could not be read" in facts_fill.read_report(cid, 1)["summary"]


def test_a_transcript_subject_project_reads_only_the_transcript(cid):
    t = db.add_file(cid, "transcript", "transcript.txt", b"Semester 7: Machine Design")
    db.add_file(cid, "letter", "letter.txt", b"Role: Welder on a different project")
    p = _project(cid, "Machine Design (coursework)", ce_no=1)
    plist = projects.load(cid)
    plist[0]["transcript_only"] = True
    db.kv_set(cid, "projects", plist)
    facts_fill.fill_facts(cid, 1, "")
    assert [r["file"] for r in facts_fill.read_report(cid, 1)["files"]] == ["transcript.txt"]
    assert facts.get_facts(cid, 1)["fields"]["role"] == ""
