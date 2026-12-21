"""A second generate_all must not silently replace the applicant's notes, the own-work confirmation or confirmed facts,
and a review tick must stop holding when the evidence it rests on changes. Offline mock mode, fake client only."""
import pytest

from core import db, draft, extract, facts, outline, pipeline, projects

DETAILS = """Role: Student designer
Tools and software: CAD software; FEA software
Standards: IS 1608; ISO 6892-1
Solo or team: solo
Organisation: Sample Institute of Technology
Steps: Designed the grip; Ran the analysis
Results: Stress stayed below yield
Problems: Mesh failed near an edge"""


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()
    c = extract.create_demo_case()
    for i in range(1, 4):
        projects.add_manual_candidate(c, f"Client described project {i}", "told by client", "client said so", "academic")
    return c


def notes(cid):
    return db.get_case(cid)["notes"]


def test_new_details_are_added_to_the_saved_notes_never_instead_of_them(cid):
    base = notes(cid)  # the demo client already has a note of its own
    assert base
    pipeline.generate_all(cid, DETAILS, "Test Lead")
    assert notes(cid) == f"{base}\n\n{DETAILS}"
    pipeline.generate_all(cid, "Extra: the client also ran a second test.", "Test Lead")
    assert notes(cid) == f"{base}\n\n{DETAILS}\n\nExtra: the client also ran a second test."
    saved = notes(cid)
    pipeline.generate_all(cid, DETAILS, "Test Lead")  # the same text again, or nothing: no change
    pipeline.generate_all(cid, "", "Test Lead")
    assert notes(cid) == saved


def test_an_existing_confirmation_keeps_its_name_and_date(cid):
    pipeline.generate_all(cid, DETAILS, "First Person")
    first = facts.get_facts(cid, 1)
    pipeline.generate_all(cid, DETAILS, "Someone Else")
    again = facts.get_facts(cid, 1)
    assert again["attested_by"] == "First Person" and again["attested_at"] == first["attested_at"]


def test_confirmed_information_survives_a_second_run(cid):
    pipeline.generate_all(cid, DETAILS, "Test Lead")
    mine = facts.get_facts(cid, 1)
    mine["fields"]["role"] = "Role the applicant wrote"
    facts.save_facts(cid, 1, mine)
    profile = db.kv_get(cid, "profile")
    db.kv_set(cid, "profile", {**profile, "confirmed": True})
    chosen = [p["id"] for p in projects.load(cid) if p.get("selected")]
    pipeline.generate_all(cid, "Role: a different role\n" + DETAILS, "Someone Else")
    assert facts.get_facts(cid, 1)["fields"]["role"] == "Role the applicant wrote"
    assert db.kv_get(cid, "profile")["confirmed"] is True
    assert [p["id"] for p in projects.load(cid) if p.get("selected")] == chosen


def test_a_tick_stops_holding_when_the_evidence_it_rests_on_changes(cid):
    pipeline.generate_all(cid, DETAILS, "Test Lead")
    for k in ("codes", "intro"):
        draft.mark_reviewed(cid, 1, k, "Applicant")
    assert {"codes", "intro"} <= set(draft.sections_reviewed(cid, 1))
    f = facts.get_facts(cid, 1)
    f["fields"]["standards"] = ["IS 1608", "ISO 6892-1", "ASTM E8"]  # a fact the codes section is written from
    facts.save_facts(cid, 1, f)
    assert "codes" not in draft.sections_reviewed(cid, 1) and "intro" in draft.sections_reviewed(cid, 1)
    assert "codes" in db.kv_get(cid, "reviewed:1")  # the record is kept, only its force is gone
    draft.mark_reviewed(cid, 1, "codes", "Applicant")  # the applicant can confirm the changed section again
    assert "codes" in draft.sections_reviewed(cid, 1)
    evidence = db.kv_get(cid, "evidence:1")
    evidence["files"].append({"file": "new.docx", "text": "The IS 1608 standard was checked again."})
    db.kv_set(cid, "evidence:1", evidence)
    assert set(draft.sections_reviewed(cid, 1)) == {"intro"}
    assert "codes" in db.kv_get(cid, "reviewed:1")


def test_a_tick_without_an_evidence_fingerprint_is_still_held_by_its_text(cid):
    pipeline.generate_all(cid, DETAILS, "Test Lead")
    draft.mark_reviewed(cid, 1, "codes", "Applicant")
    rec = db.kv_get(cid, "reviewed:1")
    rec["codes"].pop("basis")  # a tick given before evidence fingerprints existed
    db.kv_set(cid, "reviewed:1", rec)
    assert "codes" in draft.sections_reviewed(cid, 1)
    outline.save_text(cid, 1, "codes", "Edited.")
    assert "codes" not in draft.sections_reviewed(cid, 1)
