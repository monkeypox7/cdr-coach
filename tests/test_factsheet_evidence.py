"""Wider Fact Sheet (optional fields) and the original evidence the draft writer and the reviewer read.
Temp DB, offline mock, synthetic fake client only."""
import pytest

from core import db, draft, facts, facts_fill, llm, projects, verify

NEW = [k for k, _, _ in facts.EXTRA]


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


def _spy(monkeypatch):
    seen = {}
    real = llm.call

    def call(step, prompt, **kw):
        seen.setdefault(step, prompt)
        return real(step, prompt, **kw)

    monkeypatch.setattr(llm, "call", call)
    return seen


# ---- the wider Fact Sheet ------------------------------------------------------------------------

def test_an_old_saved_sheet_loads_with_every_new_field_empty(cid):
    p = _project(cid, "Pump design", ce_no=1)
    db.kv_set(cid, "facts:1", {"project_id": p["id"], "qa": [], "fields": {"title": "Pump design", "tools": ["CAD"]}})
    fl = facts.get_facts(cid, 1)["fields"]
    assert fl["title"] == "Pump design" and fl["tools"] == ["CAD"]  # what was saved stays
    assert all(fl[k] == ([] if k in facts.LIST_KEYS else "") for k in NEW) and len(NEW) == 13  # 12 + people (Organizational Chart)


def test_the_new_fields_are_optional_never_missing_and_never_asked(cid):
    p = _project(cid, "Pump design", ce_no=1)
    before = facts.missing_fields(facts.get_facts(cid, 1))
    full = facts.get_facts(cid, 1)
    full["fields"].update(background="Water was short.", objectives="Raise the head\nCut the noise", learning="Pump sizing")
    saved = facts.save_facts(cid, 1, full)
    assert saved["fields"]["objectives"] == ["Raise the head", "Cut the noise"]  # one item per line
    assert facts.missing_fields(saved) == before  # filled or empty: the list of required blanks does not change
    assert not set(NEW) & {k for k, _ in facts._gaps(saved["fields"])}
    assert facts.generate_questions(cid, {**p, "ce_no": 1}) and all(
        facts.QUESTION[k] not in facts._base_questions(saved["fields"]) for k in NEW)


def test_the_reader_is_asked_for_every_field_and_keeps_only_quoted_new_facts(cid, monkeypatch):
    f = db.add_file(cid, "project", "report.txt", b"Background: Farms lacked water in the dry season.\n"
                                                  b"Objectives: Raise the head; Cut the noise\nTesting: Flow was checked on a test bench.")
    _project(cid, "Pump design", f["id"], ce_no=1)
    seen = _spy(monkeypatch)
    facts_fill.fill_facts(cid, 1, "")
    for k in NEW:
        assert f"- {k}:" in seen["facts"]  # every optional field is part of the question to the model
    fl = facts.get_facts(cid, 1)["fields"]
    assert fl["background"] == "Farms lacked water in the dry season."
    assert fl["objectives"] == ["Raise the head", "Cut the noise"] and fl["testing"] == ["Flow was checked on a test bench."]
    assert facts_fill.read_report(cid, 1)["found"]["Objectives"] == ["report.txt"]


def test_a_new_fact_without_a_quote_in_the_files_is_dropped_and_reported(cid, monkeypatch):
    f = db.add_file(cid, "project", "report.txt", b"We built a pump.")
    _project(cid, "Pump", f["id"], ce_no=1)
    made_up = {"other_facts": ["The pump ran for 9000 hours"], "learning": "I learned CFD",
               "quotes": [{"field": "other_facts", "quote": "ran for 9000 hours"},
                          {"field": "learning", "quote": "We built a pump."}]}
    monkeypatch.setattr(facts_fill.llm, "call", lambda *a, **k: made_up)
    out = facts_fill.fill_facts(cid, 1, "")
    fl = facts.get_facts(cid, 1)["fields"]
    assert fl["other_facts"] == [] and "Other facts" in out["unconfirmed"]
    assert not fl["learning"] and "What you gained" in out["unconfirmed"]  # unrelated quotes are not evidence


def test_a_value_a_person_already_gave_is_never_overwritten(cid):
    f = db.add_file(cid, "project", "report.txt", b"Background: The file's version.")
    _project(cid, "Pump", f["id"], ce_no=1)
    sheet = facts.get_facts(cid, 1)
    sheet["fields"]["background"] = "The applicant's own words."
    facts.save_facts(cid, 1, sheet)
    facts_fill.fill_facts(cid, 1, "")
    assert facts.get_facts(cid, 1)["fields"]["background"] == "The applicant's own words."


# ---- original evidence ---------------------------------------------------------------------------

def test_evidence_is_this_projects_own_files_only(cid):
    mine = db.add_file(cid, "project", "pump_report.txt", b"Pump report: the impeller was 120 mm wide.")
    other = db.add_file(cid, "project", "bridge_report.txt", b"Bridge report: the span was 40 m.")
    db.add_file(cid, "letter", "letter.txt", b"Role: Welder on a different job")
    _project(cid, "Pump design", mine["id"], ce_no=1)
    _project(cid, "Bridge design", other["id"])
    facts_fill.fill_facts(cid, 1, "")
    text = facts_fill.evidence_text(cid, 1)
    assert text == "[file] pump_report.txt\nPump report: the impeller was 120 mm wide."
    assert "Bridge" not in text and "Welder" not in text  # the other project and the pool files stay out


def test_a_long_file_keeps_its_relevant_part_inside_the_evidence_budget(cid, monkeypatch):
    monkeypatch.setattr(facts_fill, "EVIDENCE", 2500)
    monkeypatch.setattr(facts_fill, "PASSAGE", 400)
    body = "\n\n".join(f"Chapter {i}: general text about welding and nothing else here. " * 5 for i in range(40))
    f = db.add_file(cid, "project", "r.txt", ("Title page\n\n" + body + "\n\nThe pump impeller reached 30 m head.").encode())
    _project(cid, "Pump impeller", f["id"], ce_no=1)
    facts_fill.fill_facts(cid, 1, "")
    text = facts_fill.evidence_text(cid, 1)
    assert "Title page" in text and "The pump impeller reached 30 m head." in text
    assert "less relevant part(s) left out" in text and len(text) < 2500 + 400


def test_no_evidence_for_a_transcript_subject_project_or_after_the_project_changes(cid):
    t = db.add_file(cid, "transcript", "transcript.txt", b"Semester 7: Machine Design")
    p = _project(cid, "Machine Design (coursework)", ce_no=1)
    plist = projects.load(cid)
    plist[0]["transcript_only"] = True
    db.kv_set(cid, "projects", plist)
    facts_fill.fill_facts(cid, 1, "")
    assert facts_fill.evidence_text(cid, 1) == ""
    f = db.add_file(cid, "project", "r.txt", b"Role: Designer")
    q = _project(cid, "Pump", f["id"], ce_no=2)
    facts_fill.fill_facts(cid, 2, "")
    assert facts_fill.evidence_text(cid, 2)
    projects.assign(cid, {2: p["id"]})  # CE 2 now has another project: the old evidence must not follow it
    assert facts_fill.evidence_text(cid, 2) == "" and q["id"] != p["id"]


def test_evidence_is_saved_again_on_a_repeat_run_that_needs_no_model_call(cid):
    f = db.add_file(cid, "project", "r.txt", b"Role: Designer of the pump")
    _project(cid, "Pump", f["id"], ce_no=1)
    facts_fill.fill_facts(cid, 1, "")
    db.kv_set(cid, "evidence:1", {})  # lost, for example
    assert facts_fill.fill_facts(cid, 1, "")["filled"] == []  # same material: no second call
    assert "Designer of the pump" in facts_fill.evidence_text(cid, 1)


# ---- the writer and the reviewer read it ----------------------------------------------------------

def _drafted(cid, monkeypatch):
    f = db.add_file(cid, "project", "r.txt", b"Role: Designer of the pump\nThe test bench reading was 7342 units.")
    _project(cid, "Pump", f["id"], ce_no=1)
    facts_fill.fill_facts(cid, 1, "")
    facts.attest(cid, 1, "Test Client One")
    seen = _spy(monkeypatch)
    draft.draft_ce(cid, 1)
    return seen


def test_the_writer_and_the_reviewer_both_get_the_evidence(cid, monkeypatch):
    seen = _drafted(cid, monkeypatch)
    assert "ORIGINAL EVIDENCE" in seen["draft"] and "The test bench reading was 7342 units." in seen["draft"]
    assert "ORIGINAL EVIDENCE" in seen[verify.STEP] and "The test bench reading was 7342 units." in seen[verify.STEP]
    assert "ORIGINAL EVIDENCE" in draft.SYSTEM and "ORIGINAL EVIDENCE" in verify.SYSTEM


def test_without_evidence_the_prompts_are_unchanged(cid, monkeypatch):
    p = _project(cid, "Pump", ce_no=1)
    sheet = facts.get_facts(cid, 1)
    prompt = draft._prompt(["intro"], p, sheet, {}, [], [], None)
    assert "ORIGINAL EVIDENCE" not in prompt
    assert "ORIGINAL EVIDENCE" in draft._prompt(["intro"], p, sheet, {}, [], [], None, "[file] r.txt\nsome text")
    assert draft._audit_material("src", None) == "src"
    assert draft._audit_material("src", None, "words").endswith("backed):\nwords")


def test_the_fact_sheet_source_stays_strict_evidence_is_added_only_in_the_claim_check(cid, monkeypatch):
    # _source_text and _unsupported_numbers stay Fact Sheet only. draft._claim_findings adds the project's own verified
    # evidence on top (tests/test_completion_v21.py: a live run flagged 89 of 89 numbers that the client's files state).
    _drafted(cid, monkeypatch)
    f, p = facts.get_facts(cid, 1), projects.for_ce(cid, 1)
    assert "7342" not in draft._source_text(cid, f, p)  # a number only the evidence holds is still flagged (D-NUM)
    found = draft._unsupported_numbers({"pea": "The reading was 7342 units."}, draft._source_text(cid, f, p))
    assert found and "7342" in found[0]["message"]


def test_the_facts_prompt_asks_for_one_quote_per_list_item():
    # A live run returned ONE quote for a 12-step list, so 11 steps failed the quote check and the Fact Sheet stayed empty.
    assert "one quote entry for EACH item" in facts_fill.SYSTEM
