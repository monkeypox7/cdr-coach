"""Wizard pipeline: status progression, automatic analysis, reset. Offline mock mode, temp DB, fake client only."""
import pytest

from core import db, export, extract, facts, outline, pipeline, projects, templates


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()
    return extract.create_demo_case()


FACTS = {"fields": {
    "title": "Tensile test of a specimen", "location": "Sample Institute, City", "duration": "Jan 2020 - Jun 2020",
    "role": "Student designer", "team": "solo", "organisation": "Sample Institute of Technology",
    "tools": ["CAD software", "FEA software"], "parameters": ["Length chosen by me"], "steps": ["Designed", "Analysed"],
    "results": ["Stress below yield"], "creative_idea": "Used a tapered grip",
    "problems": ["Problem: mesh failed | Cause: sharp edge | Fix: added fillet",
                 "Problem: slip in grip | Cause: smooth jaw | Fix: knurled jaw"],
    "standards": ["IS 1608", "ISO 6892-1"]}}


def _add_two(cid):
    for i in (1, 2):
        projects.add_manual_candidate(cid, f"Client described project {i}", "told by client", "client said so",
                                      "academic")


def _confirm(cid):
    profile = db.kv_get(cid, "profile")
    profile["confirmed"] = True
    db.kv_set(cid, "profile", profile)
    db.gate_set(cid, "G1", "TL")


def test_status_progression(cid):
    assert pipeline.status(cid) == {"documents": "active", **{s: "todo" for s in pipeline.STEPS[1:]}}

    pipeline.analyze(cid)
    assert pipeline.status(cid)["documents"] == "done"
    assert pipeline.status(cid)["details"] == "active"

    _confirm(cid)
    st = pipeline.status(cid)
    assert st["details"] == "done" and st["projects"] == "active" and st["questions"] == "todo"

    _add_two(cid)
    pipeline.analyze(cid)  # picks 3 and prepares questions
    st = pipeline.status(cid)
    assert st["projects"] == "done" and st["questions"] == "active" and st["drafts"] == "todo"

    for n in pipeline.CES:
        facts.save_facts(cid, n, FACTS)
        facts.attest(cid, n, "Test Client One")
    st = pipeline.status(cid)
    assert st["questions"] == "done" and st["drafts"] == "active"

    for n in pipeline.CES:
        for s in templates.SECTIONS:
            outline.save_text(cid, n, s["key"], "I worked on this part myself.")
    assert pipeline.status(cid)["drafts"] == "done"
    assert pipeline.status(cid)["download"] == "active"

    for g in ("G2", "G3", "G4"):
        db.gate_set(cid, g, "TL")
    export.export_pack(cid)
    assert set(pipeline.status(cid).values()) == {"done"}


def test_later_step_is_todo_even_if_its_data_exists(cid):
    for n in pipeline.CES:
        for s in templates.SECTIONS:
            outline.save_text(cid, n, s["key"], "text")
    st = pipeline.status(cid)
    assert st["documents"] == "active" and st["drafts"] == "todo"


def test_analyze_never_invents_candidates(cid):
    r1 = pipeline.analyze(cid)
    plist = projects.load(cid)
    assert r1["ok"] and r1["errors"] == []
    assert r1["candidates"] == len(plist) < 3
    assert all(p["evidence"] for p in plist)
    assert r1["selected"] == 0 and not any(p["selected"] for p in plist)

    r2 = pipeline.analyze(cid)
    assert (r2["candidates"], r2["selected"]) == (r1["candidates"], 0)
    assert projects.load(cid) == plist  # idempotent


def test_analyze_picks_top_three_and_keeps_selection(cid):
    pipeline.analyze(cid)
    _add_two(cid)
    r = pipeline.analyze(cid)
    plist = projects.load(cid)
    top = [p["id"] for p in plist][:3]
    assert r["selected"] == 3 and r["questions"] > 0
    assert [projects.for_ce(cid, n)["id"] for n in pipeline.CES] == top
    assert all(facts.get_facts(cid, n)["qa"] for n in pipeline.CES)

    mine = {1: plist[3]["id"], 2: plist[0]["id"], 3: plist[1]["id"]}
    projects.assign(cid, mine)
    again = pipeline.analyze(cid)
    assert again["selected"] == 3
    assert {n: projects.for_ce(cid, n)["id"] for n in pipeline.CES} == mine


def test_analyze_keeps_answered_questions(cid):
    pipeline.analyze(cid)
    _add_two(cid)
    pipeline.analyze(cid)
    f = facts.get_facts(cid, 1)
    f["qa"][0]["a"] = "my own answer"
    facts.save_facts(cid, 1, f)
    pipeline.analyze(cid)
    assert facts.get_facts(cid, 1)["qa"][0]["a"] == "my own answer"


def test_confirmed_profile_is_not_overwritten_unless_forced(cid):
    pipeline.analyze(cid)
    profile = db.kv_get(cid, "profile")
    profile["cv"]["software"] = ["Edited By Team"]
    db.kv_set(cid, "profile", profile)
    _confirm(cid)
    db.kv_set(cid, "profile", {**db.kv_get(cid, "profile"), "confirmed": True})

    pipeline.analyze(cid)
    assert db.kv_get(cid, "profile")["cv"]["software"] == ["Edited By Team"]
    assert db.kv_get(cid, "profile")["confirmed"] is True and db.gates(cid)["G1"]

    pipeline.analyze(cid, force=True)
    assert db.kv_get(cid, "profile")["cv"]["software"] != ["Edited By Team"]
    assert db.kv_get(cid, "profile")["confirmed"] is False and db.gates(cid)["G1"] is None


def test_progress_labels_and_fractions(cid):
    seen = []
    pipeline.analyze(cid, on_progress=lambda label, frac: seen.append((label, frac)))
    assert [l for l, _ in seen] == ["Reading documents", "Finding the client's projects",
                                     "Choosing the three best matches", "Preparing questions", "Done"]
    fracs = [f for _, f in seen]
    assert fracs == sorted(set(fracs)) and fracs[0] == 0 and fracs[-1] == 1


def test_a_failed_stage_gives_a_plain_message_and_later_stages_run(cid, monkeypatch):
    def boom(_):
        raise RuntimeError("secret detail")
    monkeypatch.setattr(extract, "build_profile", boom)
    r = pipeline.analyze(cid)
    assert r["ok"] is False and r["errors"] == ["Could not read the documents. Please try again."]
    assert r["candidates"] >= 1  # the own project file is still found


def test_analyze_without_documents_does_not_raise(cid):
    empty = db.create_case("TS-0099")
    r = pipeline.analyze(empty)
    assert r["ok"] is False and "Upload at least one transcript and one resume." in r["errors"]
    assert r["candidates"] == 0 and r["selected"] == 0


def test_reset_from(cid):
    pipeline.analyze(cid)
    _confirm(cid)
    for g in db.GATES:
        db.gate_set(cid, g, "TL")
    outline.save_text(cid, 1, "intro", "keep me")
    pack = db.DATA / "cases" / cid / "output" / "pack.zip"
    pack.parent.mkdir(exist_ok=True)
    pack.write_bytes(b"zip")

    pipeline.reset_from(cid, "drafts")
    assert [g for g, v in db.gates(cid).items() if v] == ["G1", "G2", "G3"] and not pack.exists()

    pipeline.reset_from(cid, "documents")
    assert db.kv_get(cid, "profile")["confirmed"] is False
    assert not any(db.gates(cid).values())
    assert outline.load_text(cid, 1, "intro") == "keep me"
    with pytest.raises(ValueError):
        pipeline.reset_from(cid, "nope")


def test_summary(cid):
    pipeline.analyze(cid)
    _add_two(cid)
    pipeline.analyze(cid)
    outline.save_text(cid, 2, "intro", "one two three")
    s = pipeline.summary(cid)
    assert s["files"] == {"transcript": 1, "resume": 1, "letter": 1, "project": 1, "draft": 0}
    assert s["education"] == 1 and s["employment"] == 1
    assert s["candidates"] == len(projects.load(cid)) and s["selected"] == 3
    assert s["words"] == {1: 0, 2: 3, 3: 0}
    assert all(n > 0 for n in s["missing"].values())
    assert s["sources"] == 0
