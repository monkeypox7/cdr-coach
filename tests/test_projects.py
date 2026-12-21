"""Tests for core/projects.py and core/facts.py. Synthetic fake client only; DB and files live in tmp_path."""
import itertools

import pytest

from core import db, facts, llm, projects

PROFILE = {
    "education": [{"subjects": [
        {"semester": 3, "name": "Engineering Drawing"},
        {"semester": 7, "name": "Heat Transfer"},
        {"semester": 8, "name": "Machine Design"},
        {"semester": 6, "name": "Fluid Mechanics"}]}],
    "cv": {"projects_mentioned": [
        {"title": "Boiler tube study", "context": "academic", "description": "Heat Transfer analysis of tubes"},
        {"title": "Pump rig", "context": "work", "description": "Test rig at the plant"}],
        "employment": []},
    "letters": [],
}


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path / "data")
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "data" / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    c = db.create_case("TS-0001")
    db.kv_set(c, "profile", PROFILE)
    return c


def cand(title, evidence=True, subjects=(), source_type="academic", file_id=None):
    ev = [{"file_id": file_id, "note": "told by client"}] if evidence else []
    return {"title": title, "source_type": source_type, "description": "", "evidence": ev,
            "subjects": list(subjects), "gaps": []}


_IDS = itertools.count()


def fake_llm(monkeypatch, candidates):
    monkeypatch.setattr(llm, "call", lambda *a, **k: {"candidates": candidates})
    # these tests change the model's answer, not its input, so the same-input skip must never fire
    monkeypatch.setattr(llm, "fingerprint", lambda *a: str(next(_IDS)))


def sel(pid, ce, evidence=True):
    return {"id": pid, "title": pid, "evidence": [{"note": "x"}] if evidence else [], "selected": True, "ce_no": ce}


def pool(n):
    return [{"id": f"p{i}", "title": f"P{i}", "evidence": [{"note": "x"}], "selected": False, "ce_no": None}
            for i in range(n)]


# ---- projects.py ------------------------------------------------------------
def test_find_drops_evidenceless_and_sorts_by_semester(cid, monkeypatch):
    fake_llm(monkeypatch, [
        cand("Low semester", subjects=["Engineering Drawing"]),
        cand("No evidence", evidence=False, subjects=["Machine Design"]),
        cand("Top semester", subjects=["machine design", "Not on transcript"]),
        cand("Mid semester", subjects=["Heat Transfer"]),
        cand("Bad file ref", file_id=999, subjects=["Machine Design"]),
    ])
    out = projects.find_candidates(cid)
    assert [p["title"] for p in out] == ["Top semester", "Mid semester", "Low semester"]
    assert out[0]["subjects"] == [{"name": "Machine Design", "semester": 8, "last3": True}]
    assert all(p["evidence"] for p in out)
    assert [p["id"] for p in out] == ["p2", "p3", "p1"]
    assert projects.load(cid) == out


def test_find_offline_uses_only_client_material(cid):
    db.add_file(cid, "project", "Final Report.txt", b"my project", "text/plain")
    titles = [p["title"] for p in projects.find_candidates(cid)]
    assert sorted(titles) == ["Boiler tube study", "Final Report", "Pump rig"]
    boiler = next(p for p in projects.load(cid) if p["title"] == "Boiler tube study")
    assert boiler["subjects"] == [{"name": "Heat Transfer", "semester": 7, "last3": True}]
    assert boiler["source_type"] == "academic"


def test_find_with_no_material_calls_nothing_and_invents_nothing(cid, monkeypatch):
    db.kv_set(cid, "profile", {})

    def boom(*a, **k):
        raise AssertionError("llm must not be called without material")
    monkeypatch.setattr(llm, "call", boom)
    assert projects.find_candidates(cid) == []


def test_find_keeps_manual_and_selected(cid, monkeypatch):
    projects.add_manual_candidate(cid, "Lab bench", "", "client said so", "academic")
    fake_llm(monkeypatch, [cand("A"), cand("B")])
    projects.find_candidates(cid)
    ids = {p["title"]: p["id"] for p in projects.load(cid)}
    projects.assign(cid, {1: ids["A"]})
    fake_llm(monkeypatch, [cand("C"), cand("A")])
    titles = sorted(p["title"] for p in projects.find_candidates(cid))
    assert titles == ["A", "C", "Lab bench"]


def labelled(title, kind=None, scope=None, solo=None, subjects=(), **extra):
    c = cand(title, subjects=subjects)
    c.update({k: v for k, v in (("kind", kind), ("scope", scope), ("solo", solo)) if v is not None}, **extra)
    return c


def test_rank_key_puts_small_solo_design_first_and_transcript_only_last():
    small = labelled("Small", "design", "small", True)
    medium = labelled("Medium", "design", "medium", True)
    large = labelled("Large", "design", "large", True)
    lab = labelled("Lab", "research", "medium", True)
    site = labelled("Site", "build", "large", False)
    team = labelled("Team", "design", "large", False)      # needs a big team: pushed down, still ranked
    coursework = labelled("Course", "design", "small", True, transcript_only=True)
    ranked = sorted([site, coursework, lab, team, large, medium, small], key=projects.rank_key)
    assert [p["title"] for p in ranked] == ["Small", "Medium", "Large", "Lab", "Team", "Site", "Course"]
    # no labels at all (hand-added, offline mock): the old order by highest semester stays
    a, b = {"subjects": [{"semester": 3}]}, {"subjects": [{"semester": 8}]}
    assert sorted([a, b], key=projects.rank_key) == [b, a]


def test_pick_three_takes_the_easiest_three_with_evidence():
    plist = [dict(labelled("Site", "build", "large", False), id="p1"),
             dict(labelled("Medium", "design", "medium", True), id="p2"),
             dict(labelled("No evidence", "design", "small", True), id="p3", evidence=[]),
             dict(labelled("Small", "design", "small", True), id="p4"),
             dict(labelled("Lab", "research", "medium", True), id="p5"),
             dict(labelled("Large design", "design", "large", True), id="p6")]
    assert [p["id"] for p in projects.pick_three(plist)] == ["p4", "p2", "p6"]
    assert [p["id"] for p in projects.pick_three(plist[:2])] == ["p2", "p1"]   # fewer than 3: no padding
    assert projects.pick_three([]) == []


def test_find_ranks_by_scope_and_kind_and_ignores_bad_labels(cid, monkeypatch):
    fake_llm(monkeypatch, [
        labelled("Site work", "build", "large", False),
        labelled("Gear design", "design", "small", True),
        labelled("Odd labels", "magic", "huge", "yes"),
    ])
    out = projects.find_candidates(cid)
    assert [p["title"] for p in out] == ["Gear design", "Odd labels", "Site work"]
    odd = out[1]
    assert "kind" not in odd and "scope" not in odd and "solo" not in odd
    assert out[0]["kind"] == "design" and out[0]["scope"] == "small" and out[0]["solo"] is True


def test_coursework_candidates_come_only_from_the_transcript(cid, monkeypatch):
    fake_llm(monkeypatch, [
        {"title": "Gearbox for a mining truck", "source_type": "work", "description": "invented words",
         "evidence": [], "subjects": ["Machine Design"], "transcript_only": True, "kind": "design"},
        {"title": "Quantum thing", "source_type": "academic", "evidence": [], "subjects": ["Quantum Basket Weaving"],
         "transcript_only": True},
        {"title": "No subject at all", "source_type": "academic", "evidence": [], "subjects": [],
         "transcript_only": True},
        {"title": "Dup", "source_type": "academic", "evidence": [], "subjects": ["machine design"],
         "transcript_only": True},
        {"title": "x", "source_type": "academic", "evidence": [], "subjects": ["Heat Transfer"],
         "transcript_only": True, "kind": "design"},
    ])
    out = projects.find_candidates(cid)
    assert sorted(p["title"] for p in out) == ["Heat Transfer (coursework)", "Machine Design (coursework)"]
    md = next(p for p in out if p["title"].startswith("Machine"))
    assert md["source_type"] == "academic" and md["description"] == "" and md["transcript_only"] is True
    assert md["evidence"] == [{"file_id": None, "note": "Transcript entry: Machine Design, semester 8"}]
    assert md["subjects"] == [{"name": "Machine Design", "semester": 8, "last3": True}]
    assert projects.TRANSCRIPT_GAP in md["gaps"] and md["kind"] == "design"
    assert not any("invented" in str(p) or "mining" in str(p) for p in out)


def test_coursework_only_fills_up_to_three_and_ranks_after_real_projects(cid, monkeypatch):
    def cw(name, kind):
        return {"title": "t", "source_type": "academic", "evidence": [], "subjects": [name],
                "transcript_only": True, "kind": kind}
    fake_llm(monkeypatch, [cw("Fluid Mechanics", "other"), cw("Machine Design", "design"),
                           labelled("Real one", "build", "large", False), cw("Heat Transfer", "other")])
    out = projects.find_candidates(cid)
    assert [p["title"] for p in out] == ["Real one", "Machine Design (coursework)", "Heat Transfer (coursework)"]
    fake_llm(monkeypatch, [labelled("R1"), labelled("R2"), labelled("R3"), cw("Machine Design", "design")])
    assert not any(p.get("transcript_only") for p in projects.find_candidates(cid))  # 3 real: no coursework


def test_find_saves_the_reason_a_file_gave_no_candidate(cid, monkeypatch):
    f = db.add_file(cid, "project", "a.txt", b"x", "text/plain")
    monkeypatch.setattr(llm, "call", lambda *a, **k: {
        "candidates": [cand("Real", file_id=f["id"])],
        "skipped_files": [{"file_id": f["id"], "reason": "looks like lecture notes"},
                          {"file_id": 999, "reason": "not a file of this case"}]})
    projects.find_candidates(cid)
    assert db.kv_get(cid, "projects_skipped") == [{"file_id": f["id"], "reason": "looks like lecture notes"}]


def test_analyze_auto_choice_takes_the_easiest_design_projects(cid, monkeypatch):
    from core import extract, pipeline
    monkeypatch.setattr(extract, "build_profile", lambda c: {"flags": []})
    fake_llm(monkeypatch, [
        labelled("Site work", "build", "large", False),
        labelled("Lab study", "research", "medium", True),
        labelled("Small design", "design", "small", True),
        labelled("Medium design", "design", "medium", True),
        labelled("Large design", "design", "large", True),
    ])
    res = pipeline.analyze(cid, ask=False)
    assert res["candidates"] == 5 and res["selected"] == 3
    assert [projects.for_ce(cid, n)["title"] for n in (1, 2, 3)] == ["Small design", "Medium design", "Large design"]


def test_readiness_two_vs_three(cid):
    ready, msgs = projects.readiness(pool(2))
    assert not ready
    assert "1 more real project" in msgs[0]
    assert any("coursework" in m for m in msgs) and any("final-year" in m for m in msgs)
    three = pool(3)
    ready, msgs = projects.readiness(three)
    assert not ready and "Select exactly 3" in msgs[0]
    for i, p in enumerate(three, 1):
        p.update(selected=True, ce_no=i)
    assert projects.readiness(three) == (True, [])
    three[2]["ce_no"] = 2
    assert not projects.readiness(three)[0]
    three[2].update(ce_no=3, evidence=[])
    assert not projects.readiness(three)[0]
    assert not projects.readiness([sel("a", 1), sel("b", 2), sel("c", 3, evidence=False)])[0]


def test_manual_add_requires_evidence(cid):
    with pytest.raises(ValueError):
        projects.add_manual_candidate(cid, "Gearbox", "d", "   ", "academic")
    with pytest.raises(ValueError):
        projects.add_manual_candidate(cid, "", "d", "told us", "academic")
    with pytest.raises(ValueError):
        projects.add_manual_candidate(cid, "Gearbox", "d", "told us", "outside")
    with pytest.raises(ValueError):
        projects.add_manual_candidate(cid, "Gearbox", "d", "see file", "own_file", file_id=42)
    assert projects.load(cid) == []
    f = db.add_file(cid, "project", "gear.txt", b"x", "text/plain")
    c = projects.add_manual_candidate(cid, "Gearbox", "d", "see file", "own_file", file_id=f["id"],
                                      subjects=["Machine Design"])
    assert c["evidence"] == [{"file_id": f["id"], "note": "see file"}]
    assert c["subjects"] == [{"name": "Machine Design", "semester": 8, "last3": True}] and c["manual"]
    with pytest.raises(ValueError):
        projects.add_manual_candidate(cid, "gearbox", "d", "again", "academic")
    projects.remove_candidate(cid, c["id"])
    assert projects.load(cid) == []


def test_assign_rules(cid):
    for t in "ABCD":
        projects.add_manual_candidate(cid, t, "", "told us", "academic")
    ids = {p["title"]: p["id"] for p in projects.load(cid)}
    with pytest.raises(ValueError):
        projects.assign(cid, {1: ids["A"], 2: ids["A"]})
    with pytest.raises(ValueError):
        projects.assign(cid, {4: ids["A"]})
    with pytest.raises(ValueError):
        projects.assign(cid, {1: "nope"})
    projects.assign(cid, {1: ids["A"], 2: ids["B"], 3: ids["C"]})
    assert projects.readiness(projects.load(cid))[0]
    assert projects.for_ce(cid, 2)["title"] == "B"
    projects.assign(cid, {1: ids["D"]})
    assert [p["title"] for p in projects.load(cid) if p["selected"]] == ["D"]


# ---- facts.py ---------------------------------------------------------------
def full_fields():
    return {"title": "Boiler study", "location": "Pokhara, Nepal", "duration": "Jan 2019 - Jun 2019",
            "role": "Analyst", "team": "team", "team_size": 3, "organisation": "Fake University",
            "tools": ["ANSYS"], "parameters": ["tube diameter 25 mm"], "standards": ["IS 2825", "ISO 9001"],
            "steps": ["Set up model", "Run cases"], "results": ["12 percent lower loss"],
            "problems": [facts.join_problem("Mesh failed", "Bad aspect ratio", "Remeshed"),
                         facts.join_problem("Leak", "Loose seal", "Replaced seal")],
            "creative_idea": "Added a baffle", "team_tasks": "I split tasks weekly"}


def test_missing_fields():
    assert len(facts.missing_fields({})) == 10  # applicability, creativity, challenges and standards are not assumed
    assert "Solo or team" in facts.missing_fields({})
    f = {"fields": full_fields()}
    assert facts.missing_fields(f) == []
    f["fields"]["team"] = "solo"
    f["fields"]["team_tasks"] = ""
    assert facts.missing_fields(f) == []
    f["fields"]["team"] = "team"
    f["fields"]["team_size"] = 1
    f["fields"]["team_tasks"] = ""
    assert facts.missing_fields(f) == ["Team tasks"]
    f["fields"].update(team="solo", standards=["IS 2825"], problems=[facts.join_problem("Leak", "", "Fixed")],
                       title="  ")
    assert facts.missing_fields(f) == ["Project title"]


def test_save_normalizes_and_roundtrips(cid):
    projects.add_manual_candidate(cid, "A", "", "told us", "academic")
    projects.assign(cid, {1: projects.load(cid)[0]["id"]})
    raw = full_fields()
    raw.update(tools="ANSYS\n\n  CATIA  ", steps=["a", " ", "b"], problems=[facts.join_problem("", "", ""),
                                                                           "Leak | x"])
    saved = facts.save_facts(cid, 1, {"fields": raw, "qa": [{"q": " Q? ", "a": " ans "}, {"q": "", "a": "z"}]})
    assert saved["fields"]["tools"] == ["ANSYS", "CATIA"] and saved["fields"]["steps"] == ["a", "b"]
    assert saved["qa"] == [{"q": "Q?", "a": "ans"}]
    assert saved["project_id"] == projects.load(cid)[0]["id"]
    assert facts.get_facts(cid, 1) == saved == db.kv_get(cid, "facts:1")
    assert facts.split_problem(facts.join_problem("a|b", "c\nd", "e")) == ("a b", "c d", "e")


def test_facts_belong_to_the_assigned_project(cid):
    for t in "AB":
        projects.add_manual_candidate(cid, t, "", "told us", "academic")
    ids = {p["title"]: p["id"] for p in projects.load(cid)}
    projects.assign(cid, {1: ids["A"]})
    facts.save_facts(cid, 1, {"fields": full_fields()})
    assert facts.get_facts(cid, 1)["fields"]["title"] == "Boiler study"
    projects.assign(cid, {1: ids["B"]})
    assert facts.get_facts(cid, 1)["fields"]["title"] == ""


def test_attest(cid):
    with pytest.raises(ValueError):
        facts.attest(cid, 1, "Sabin")          # nothing assigned to CE 1
    projects.add_manual_candidate(cid, "A", "", "told us", "academic")
    projects.assign(cid, {1: projects.load(cid)[0]["id"]})
    with pytest.raises(ValueError):
        facts.attest(cid, 1, "  ")
    f = facts.attest(cid, 1, " Client Name ")
    assert f["attested_by"] == "Client Name" and f["attested_at"]
    assert facts.get_facts(cid, 1)["attested_by"] == "Client Name"


def test_generate_questions_skips_answered(cid):
    projects.add_manual_candidate(cid, "A", "", "told us", "academic")
    projects.assign(cid, {1: projects.load(cid)[0]["id"]})
    p = projects.for_ce(cid, 1)
    qs = facts.generate_questions(cid, p)
    assert len(qs) == 10 and all("technical problem" not in q for q in qs)
    facts.save_facts(cid, 1, {"fields": full_fields()})
    assert facts.generate_questions(cid, p) == []
    part = full_fields()
    part.update(title="", problems=[facts.join_problem("Leak", "Seal", "Replaced")])
    facts.save_facts(cid, 1, {"fields": part})
    qs = facts.generate_questions(cid, p)
    assert len(qs) == 1 and "exact title" in qs[0]


def test_add_questions_keeps_answers(cid):
    projects.add_manual_candidate(cid, "A", "", "told us", "academic")
    projects.assign(cid, {1: projects.load(cid)[0]["id"]})
    facts.add_questions(cid, 1, ["Q1?", "Q2?"])
    f = facts.get_facts(cid, 1)
    f["qa"][0]["a"] = "answer"
    facts.save_facts(cid, 1, f)
    out = facts.add_questions(cid, 1, ["Q1?", "Q3?"])
    assert out["qa"] == [{"q": "Q1?", "a": "answer"}, {"q": "Q3?", "a": ""}]


def test_g2_blockers(cid):
    assert "3 real projects" in facts.g2_blockers(cid)[0]
    for t in "ABC":
        projects.add_manual_candidate(cid, t, "", "told us", "academic")
    ids = [p["id"] for p in projects.load(cid)]
    projects.assign(cid, {1: ids[0], 2: ids[1], 3: ids[2]})
    out = facts.g2_blockers(cid)
    assert len(out) == 6 and "missing" in out[0] and "attestation" in out[1]
    for n in (1, 2, 3):
        facts.save_facts(cid, n, {"fields": full_fields()})
        facts.attest(cid, n, "Client")
    assert facts.g2_blockers(cid) == []


# ---- last 3 semesters of the transcript --------------------------------------
def edu_with(total, sems):
    return {"education": [{"total_semesters": total, "subjects": [{"semester": s, "name": f"S{s}"} for s in sems]}]}


def last3(profile):
    return sorted(s["semester"] for s in projects.education_subjects(profile) if s.get("last3"))


def test_last_three_semesters_follow_the_transcript_not_a_fixed_6_7_8():
    assert last3(edu_with(8, range(1, 9))) == [6, 7, 8]
    assert last3(edu_with(6, range(1, 7))) == [4, 5, 6]
    assert last3(edu_with(10, range(1, 11))) == [8, 9, 10]
    assert last3(edu_with(0, range(1, 7))) == [4, 5, 6]        # total unknown: the highest semesters listed
    assert last3(edu_with(None, [2, 3, 5])) == [3, 5]          # a gap in the list: still the 3 highest numbers
    assert last3(edu_with(8, range(1, 5))) == []               # total known, last semesters not on file: none
    assert last3(edu_with(8, [1, 2, 9])) == [9]                # a listed semester past the total moves the end
    assert last3(edu_with(2, [1, 2])) == [1, 2]                # short course: every semester is a last one
    assert last3({"education": [{"subjects": []}]}) == [] and last3({}) == [] and last3(None) == []


def test_each_transcript_has_its_own_last_three():
    two = {"education": [
        {"total_semesters": 4, "subjects": [{"semester": 3, "name": "Diploma A"}, {"semester": 1, "name": "Diploma B"}]},
        {"total_semesters": 8, "subjects": [{"semester": 3, "name": "Degree A"}, {"semester": 7, "name": "Degree B"}]}]}
    got = {s["name"]: bool(s.get("last3")) for s in projects.education_subjects(two)}
    assert got == {"Diploma A": True, "Diploma B": False, "Degree A": False, "Degree B": True}


def test_rank_key_puts_last_three_semesters_before_cost_but_after_real_material():
    late = {**labelled("Late large", "build", "large", False), "subjects": [{"name": "X", "semester": 7, "last3": True}]}
    early = {**labelled("Early small", "design", "small", True), "subjects": [{"name": "Y", "semester": 2}]}
    none = labelled("No subject", "design", "small", True)
    cw = {**labelled("Course", "design", "small", True, transcript_only=True),
          "subjects": [{"name": "Z", "semester": 8, "last3": True}]}
    assert [p["title"] for p in sorted([cw, none, early, late], key=projects.rank_key)] == [
        "Late large", "Early small", "No subject", "Course"]
    # inside the last three: cost first, then the higher semester
    a = {**labelled("A", "design", "small", True), "subjects": [{"name": "A", "semester": 6, "last3": True}]}
    b = {**labelled("B", "design", "small", True), "subjects": [{"name": "B", "semester": 8, "last3": True}]}
    assert [p["title"] for p in sorted([a, b], key=projects.rank_key)] == ["B", "A"]
    assert projects.rank_key({"subjects": []}) == (False, True, 2, 0)


def test_a_small_early_project_no_longer_beats_a_last_semesters_one(cid, monkeypatch):
    fake_llm(monkeypatch, [
        labelled("Small early", "design", "small", True, subjects=["Engineering Drawing"]),     # semester 3
        labelled("Large late", "design", "large", True, subjects=["Machine Design"]),           # semester 8
        labelled("Mid late", "design", "medium", True, subjects=["Fluid Mechanics"]),           # semester 6
        labelled("Small, no subject", "design", "small", True)])
    out = projects.find_candidates(cid)
    assert [p["title"] for p in out] == ["Mid late", "Large late", "Small early", "Small, no subject"]
    assert [p["title"] for p in projects.pick_three(out)] == ["Mid late", "Large late", "Small early"]
    assert out[0]["subjects"] == [{"name": "Fluid Mechanics", "semester": 6, "last3": True}]
    assert out[2]["subjects"] == [{"name": "Engineering Drawing", "semester": 3}]


def test_manual_candidate_and_coursework_use_the_same_last_three(cid, monkeypatch):
    projects.add_manual_candidate(cid, "Early by hand", "", "client said so", "academic", subjects=["Engineering Drawing"])
    projects.add_manual_candidate(cid, "Late by hand", "", "client said so", "academic", subjects=["Heat Transfer"])
    assert [p["title"] for p in projects.load(cid)] == ["Late by hand", "Early by hand"]
    cw = {"title": "t", "source_type": "academic", "evidence": [], "transcript_only": True, "kind": "design"}
    fake_llm(monkeypatch, [{**cw, "subjects": ["Engineering Drawing"]}, {**cw, "subjects": ["Fluid Mechanics"]}])
    out = projects.find_candidates(cid)
    assert [p["title"] for p in out if p.get("transcript_only")] == [
        "Fluid Mechanics (coursework)", "Engineering Drawing (coursework)"]


def test_the_prompt_marks_the_last_three_semesters(cid, monkeypatch):
    seen = {}
    monkeypatch.setattr(llm, "call", lambda step, prompt, **k: seen.update(prompt=prompt) or {"candidates": []})
    projects.find_candidates(cid)
    assert '"name": "Machine Design", "semester": 8, "last3": true' in seen["prompt"]
    assert '"name": "Engineering Drawing", "semester": 3}' in seen["prompt"]
    assert "last3" in projects.SYSTEM and "6, 7" not in projects.SYSTEM and "6 to 8" not in " ".join(
        projects.QUESTIONS_FOR_CLIENT)
