"""Draft module: all 12 sections from a Fact Sheet, [MISSING] markers, kept edits, source and standard guards.
Offline mock mode, temp DB, synthetic fake client only."""
import pytest

from core import db, draft, facts, llm, outline, projects, rules, sources, templates

KEYS = [s["key"] for s in templates.SECTIONS]

FULL = {"fields": {
    "title": "Tensile test of a specimen", "location": "Sample Institute, City", "duration": "Jan 2020 - Jun 2020",
    "role": "Student designer", "team": "solo", "organisation": "Sample Institute of Technology",
    "tools": ["CAD software", "FEA software"], "parameters": ["Length chosen by me"],
    "steps": ["Designed the specimen", "Ran the analysis"], "results": ["Stress below yield", "Strain matched test"],
    "creative_idea": "a tapered grip",
    "problems": ["Problem: mesh failed | Cause: sharp edge | Fix: added fillet",
                 "Problem: slip in grip | Cause: smooth jaw | Fix: knurled jaw"],
    "standards": ["IS 1608", "ISO 6892-1"]},
    "qa": [{"q": "Which lab?", "a": "Materials lab block B"}, {"q": "Unanswered question?", "a": ""}]}
EMPTY = {"fields": {"title": "", "tools": [], "steps": [], "standards": []}}


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()
    c = db.create_case("TS-0001")
    ids = [projects.add_manual_candidate(c, f"Fake project {i}", "told by client", "client said so",
                                         "academic")["id"] for i in (1, 2, 3)]
    projects.assign(c, {1: ids[0], 2: ids[1], 3: ids[2]})
    return c


def put(cid, n, sheet, attest=True):
    facts.save_facts(cid, n, sheet)
    if attest:
        facts.attest(cid, n, "Test Client One")


def spy(monkeypatch):
    seen = {}
    real = llm.call

    def fake(step, prompt, **kw):
        if step == "draft":  # the audit that follows (claim_audit) is a later call and must not hide this one
            seen.update(step=step, prompt=prompt, **kw)
        return real(step, prompt, **kw)

    monkeypatch.setattr(llm, "call", fake)
    return seen


def test_note_text():
    assert draft.DRAFT_NOTE == ("Draft written from the client's own project facts. The client must read it, "
                                "correct it and restate it in their own words before it is used.")
    assert draft.DRAFT_NOTE.isascii() and draft.SYSTEM.isascii()


@pytest.mark.mech
def test_all_twelve_sections_from_full_sheet(cid):
    put(cid, 1, FULL)
    r = draft.draft_ce(cid, 1)
    assert list(r["sections"]) == KEYS and all(r["sections"][k].strip() for k in KEYS)
    assert r["sections"]["team"] == draft._SOLO  # individual project: one true sentence, not an empty heading
    assert all(outline.load_text(cid, 1, k) == r["sections"][k] for k in KEYS)
    s = r["sections"]
    assert "Tensile test of a specimen" in s["intro"] and "Sample Institute of Technology" in s["intro"]
    assert "[MISSING" not in s["intro"]
    assert "IS 1608" in s["codes"] and "[MISSING" not in s["codes"]
    assert "I followed IS 1608." in s["codes"] and "ISO 6892-1" in s["codes"]
    assert "a tapered grip" in s["creative"] and "knurled jaw" in s["problems"]
    assert s["duties"].splitlines() and all(ln.startswith("To ") for ln in s["duties"].splitlines())
    assert rules.figure_slots(s["pea"]) and rules.figure_slots(s["org_chart"])
    saved = db.kv_get(cid, "draft:1")
    assert saved["thin"] == r["thin"] and saved["at"]
    assert all({"rule_id", "severity", "section", "message"} <= set(x) for x in r["findings"])
    assert "pea" in r["thin"]  # the mock PEA is short, so it must be flagged, never padded


@pytest.mark.mech
def test_empty_sheet_gives_missing_markers_and_thin(cid):
    put(cid, 1, EMPTY)
    r = draft.draft_ce(cid, 1)
    for k in ("intro", "background", "nature_of_work", "pea", "summary"):
        assert "[MISSING:" in r["sections"][k], k
    assert all("[MISSING:" in r["sections"][k] and "(optional)" in r["sections"][k]
               for k in ("problems", "creative", "team", "codes"))  # a flagged blank, never an empty heading
    assert set(r["thin"]) == set(KEYS)
    assert db.kv_get(cid, "draft:1")["thin"] == r["thin"]
    assert any(x["rule_id"] == "M1" for x in r["findings"])  # the rules checker flags the blanks too


def test_overwrite_false_keeps_edits(cid, monkeypatch):
    put(cid, 1, FULL)
    outline.save_text(cid, 1, "intro", "My own words about the project.")
    r = draft.draft_ce(cid, 1)
    assert r["sections"]["intro"] == "My own words about the project."
    assert outline.load_text(cid, 1, "intro") == "My own words about the project."
    assert all(r["sections"][k].strip() for k in KEYS if k != "team")
    r = draft.draft_ce(cid, 1, overwrite=True, keep_edited=False)
    assert "Tensile test of a specimen" in r["sections"]["intro"]
    # nothing to write and no overwrite: no model call at all
    monkeypatch.setattr(llm, "call", lambda *a, **k: pytest.fail("llm called"))
    assert draft.draft_ce(cid, 1)["sections"] == r["sections"]


def test_prompt_has_only_verified_sources(cid, monkeypatch):
    put(cid, 1, FULL)
    ok = sources.add_source(cid, "paper", "Verified tensile paper", "Jane Smith, John Doe", 2019, doi="10.1/ok",
                            found_via="openalex")
    sources.add_source(cid, "paper", "Unverified secret paper", "Ann Hidden", 2021, doi="10.1/no", found_via="openalex")
    std = sources.add_source(cid, "standard", "Verified standard title", "", 2000)
    sources.verify_source(ok, "Test Reviewer")
    sources.verify_source(std, "Test Reviewer")
    seen = spy(monkeypatch)
    draft.draft_ce(cid, 1)
    p = seen["prompt"]
    assert seen["step"] == "draft" and "Smith and Doe (2019)" in p and "Verified tensile paper" in p
    assert "Unverified secret paper" not in p and "Hidden" not in p and "10.1/no" not in p
    assert "Verified standard title" not in p  # standards come only from the Fact Sheet
    assert set(seen["schema"]["properties"]["sections"]["properties"]) == set(KEYS)
    sysm = seen["system"]
    for need in ("Use ONLY the facts provided", "[MISSING: what is needed]", "never pad", "first person singular",
                 "tense that fits the facts", "[FIGURE n:", "without version numbers", "blank line", "author and year"):
        assert need in sysm, need
    assert "Materials lab block B" in p and "Unanswered question" not in p  # answered Q&A only


def test_prompt_without_verified_sources_says_cite_nothing(cid, monkeypatch):
    put(cid, 1, FULL)
    sources.add_source(cid, "paper", "Unverified secret paper", "Ann Hidden", 2021, doi="10.1/no", found_via="openalex")
    seen = spy(monkeypatch)
    draft.draft_ce(cid, 1)
    assert "Cite no paper" in seen["prompt"] and "Unverified secret paper" not in seen["prompt"]


def test_profile_used_only_when_organisation_missing(cid, monkeypatch):
    db.kv_set(cid, "profile", {"education": [{"university": "Profile University", "level": "bachelor"}],
                               "cv": {"employment": [{"employer": "Profile Works Ltd"}]}})
    put(cid, 1, FULL)
    seen = spy(monkeypatch)
    draft.draft_ce(cid, 1)
    assert "Profile University" not in seen["prompt"]
    lacking = {"fields": {**FULL["fields"], "organisation": ""}}
    put(cid, 2, lacking)
    r = draft.draft_ce(cid, 2)
    assert "Profile University" in seen["prompt"] and "bachelor" in seen["prompt"]
    assert "Profile Works Ltd" not in seen["prompt"]  # project 2 is academic, so no employer hint
    assert "Profile University" in r["sections"]["intro"]  # one university only: the mock uses it


@pytest.mark.mech
def test_no_invented_standards(cid):
    none = {"fields": {**FULL["fields"], "standards": []}}
    put(cid, 1, none)
    r = draft.draft_ce(cid, 1)
    assert r["sections"]["codes"] == "[MISSING: the codes or standards you followed (optional)]"
    assert all(not rules._codes(t) for t in r["sections"].values())
    put(cid, 2, FULL)
    r = draft.draft_ce(cid, 2)
    named = set().union(*(rules._codes(t) for t in r["sections"].values()))
    assert named == rules._codes("IS 1608 ISO 6892-1")
    assert not [x for x in r["findings"] if x["rule_id"] == "D-STD"]
    outline.save_text(cid, 2, "creative", "I followed ISO 9001 in this test.")
    flagged = [x for x in draft.draft_ce(cid, 2)["findings"] if x["rule_id"] == "D-STD"]
    assert flagged and flagged[0]["section"] == "creative" and "ISO 9001" in flagged[0]["message"]


def test_unsupported_numbers_are_found_once_per_section():
    texts = {"creative": "I tested 37 specimens. Step 9 [FIGURE 4: a 3D view] [MISSING: 12 more] to ISO 9001. "
                         "It cost 1,200 in 2020.",
             "intro": "The span was 2.5 m."}
    got = draft._unsupported_numbers(texts, "span 2.5 m, Jan 2020")
    assert [(x["section"], x["rule_id"], x["severity"]) for x in got] == [("creative", "D-NUM", "warn")]
    assert "37, 1200" in got[0]["message"]  # blanks, step and figure numbers, 3D and standard codes are not claims
    assert draft._unsupported_numbers(texts, "37 1200 2020 2.5") == []


def test_numbers_not_in_the_fact_sheet_reach_findings_and_review_flags(cid):
    put(cid, 1, FULL)
    r = draft.draft_ce(cid, 1)
    assert not [x for x in r["findings"] if x["rule_id"] == "D-NUM"]  # the offline draft only uses Fact Sheet numbers
    outline.save_text(cid, 1, "creative", "I came up with a tapered grip and tested 37 specimens.")
    hit = [x for x in draft.draft_ce(cid, 1)["findings"] if x["rule_id"] == "D-NUM"]
    assert len(hit) == 1 and hit[0]["section"] == "creative" and "37" in hit[0]["message"]
    assert any("37" in f["reason"] and f["level"] == "critical" for f in draft.review_flags(cid, 1)["creative"])
    draft.mark_reviewed(cid, 1, "creative", "Test Client One")
    assert any("37" in f["reason"] and f["level"] == "critical" for f in draft.review_flags(cid, 1)["creative"])


def test_prompt_is_evidence_first_and_sends_no_template_starters(cid, monkeypatch):
    put(cid, 1, FULL)
    seen = spy(monkeypatch)
    draft.draft_ce(cid, 1)
    assert "Never invent an experience, technical or personal" in seen["system"]
    assert "Evidence first" in seen["system"] and "decision, reason, effect" in seen["system"]
    assert "Starter phrases" not in seen["system"] + seen["prompt"]
    assert "The problem I faced was" not in seen["prompt"]  # a template sentence the model would copy
    assert "[codes] Codes and Ethics\nPurpose: " in seen["prompt"]
    assert "Evidence in the Fact Sheet: codes and standards" in seen["prompt"]


def test_evidence_line_names_the_fields_a_section_has_and_lacks():
    fl = {**FULL["fields"], "tools": []}
    assert draft._evidence("pea", fl) == ("Evidence in the Fact Sheet: work steps, codes and standards, results, "
                                          "parameters you chose. Not given: tools and software")
    assert draft._evidence("codes", {"standards": []}) == (
        "Evidence in the Fact Sheet: none, so write only [MISSING: ...] for what this section needs")
    solo = draft._evidence("team", {"team": "solo", "team_size": "", "role": "Designer", "team_tasks": ""})
    assert "team size" not in solo and "Not given: how tasks were shared" in solo  # a solo client has no team size


def test_engineering_uses_of_experience_words_are_not_invented_experiences():
    fine = ("The grip was meeting the yield requirement. Supervisory control stayed on. A supervised learning model "
            "used the training data. I drew the workshop drawing. The mesh looked realistic.")
    assert draft._unsupported_experiences({"pea": fine}, "steps: designed the grip") == []
    texts = {"team": "Meetings were held with the supervisor.",  # passive, no 'I': still an invented experience
             "summary": "I attended a training course and gained a lot of experience."}
    got = draft._unsupported_experiences(texts, "steps: designed the grip")
    assert [x["section"] for x in got] == ["team", "summary"]
    assert "meetings" in got[0]["message"] and "training" in got[1]["message"] and "learning" in got[1]["message"]


def test_a_standard_the_fact_sheet_lacks_reaches_review_flags_once(cid):
    put(cid, 1, FULL)
    draft.draft_ce(cid, 1)
    outline.save_text(cid, 1, "creative", "I came up with a tapered grip and followed ISO 9001.")
    flags = draft.review_flags(cid, 1)["creative"]
    assert any("ISO 9001" in f["reason"] and f["level"] == "critical" for f in flags)
    assert len([x for x in draft.draft_ce(cid, 1)["findings"] if x["rule_id"] == "D-STD"]) == 1


@pytest.mark.mech
def test_a_blank_line_in_duties_is_not_also_a_start_with_to_error():
    steps = "To design the grip.\nTo test it.\nTo check the results.\nTo write it up."
    assert not [x for x in rules.check_section("duties", steps + "\n[MISSING: work steps]") if x.rule_id.endswith("-TO")]
    assert [x for x in rules.check_section("duties", steps + "\nChecked it.") if x.rule_id.endswith("-TO")]


def test_a_reworded_fact_still_counts_as_used():
    fl = {"results": ["Stress below yield", "Strain matched test"], "steps": [], "tools": [], "standards": []}
    assert draft._facts_used("pea", "The stress stayed below the yield limit and the strain matched the test.", fl)
    assert not draft._facts_used("pea", "The stress stayed below the limit.", fl)  # the second result is missing


def test_a_blank_already_names_the_gap_so_no_length_flag_is_added(cid):
    put(cid, 1, FULL)
    draft.draft_ce(cid, 1)
    outline.save_text(cid, 1, "creative", "I used a tapered grip. [MISSING: why it works better]")
    assert [f["reason"] for f in draft.review_flags(cid, 1)["creative"]] == ["Missing: why it works better"]


def test_second_reader_sees_the_checked_reasoning_links(cid, monkeypatch):
    put(cid, 1, FULL)
    link = {"section": "pea", "kind": "choice", "basis": "stated", "evidence": ["slip in grip"],
            "text": "I chose a tapered grip because the jaw slipped."}
    monkeypatch.setattr(draft.reasoning, "build", lambda *a, **k: {"links": [link], "gaps": []})
    seen, real = {}, llm.call

    def fake(step, prompt, **kw):
        if step == "claim_audit":
            seen["prompt"] = prompt
        return real(step, prompt, **kw)

    monkeypatch.setattr(llm, "call", fake)
    draft.draft_ce(cid, 1)
    assert "ENGINEERING REASONING" in seen["prompt"] and link["text"] in seen["prompt"]
    assert draft._audit_material("SRC", None) == "SRC" == draft._audit_material("SRC", {"links": [], "gaps": []})


def test_offline_summary_never_claims_a_personal_gain(cid):
    put(cid, 1, FULL)
    s = draft.draft_ce(cid, 1)["sections"]["summary"]
    assert "[MISSING: what you personally gained or learned" not in s
    assert "improved my" not in s and "gained knowledge" not in s


def test_unsupported_software_is_found_once_per_section():
    texts = {"pea": "I used ANSYS and Civil 3D, then MATLAB again.", "intro": "I used CAD software."}
    got = draft._unsupported_tools(texts, "tools: CAD software, Civil3D")
    assert [(x["section"], x["rule_id"]) for x in got] == [("pea", "D-TOOL")]
    assert "ANSYS" in got[0]["message"] and "MATLAB" in got[0]["message"] and "Civil" not in got[0]["message"]
    assert draft._unsupported_tools(texts, "ANSYS Civil3D MATLAB") == []


def test_unsupported_experiences_are_found_and_blanks_are_not_claims():
    texts = {"team": "I attended weekly meetings with my supervisor and learned a lot.",
             "summary": "[MISSING: what you learned in the meetings] I worked alone.",
             "creative": "I held a meeting."}
    got = draft._unsupported_experiences(texts, "steps: designed the grip")
    assert [(x["section"], x["rule_id"]) for x in got] == [("team", "D-EXP"), ("creative", "D-EXP")]
    assert all(w in got[0]["message"] for w in ("meetings", "supervision", "learning"))
    assert draft._unsupported_experiences(texts, "weekly meeting, supervisor, learned CAD") == []


def test_invented_software_and_experiences_reach_findings_and_review_flags(cid):
    put(cid, 1, FULL)
    r = draft.draft_ce(cid, 1)
    assert not [x for x in r["findings"] if x["rule_id"] in ("D-TOOL", "D-EXP")]  # the offline draft invents none
    outline.save_text(cid, 1, "team", "I attended weekly meetings with my supervisor and ran ANSYS.")
    got = {x["rule_id"] for x in draft.draft_ce(cid, 1)["findings"] if x["section"] == "team"}
    assert {"D-TOOL", "D-EXP"} <= got
    flags = draft.review_flags(cid, 1)["team"]
    assert [f["level"] for f in flags][:2] == ["critical", "critical"]
    assert any("ANSYS" in f["reason"] for f in flags) and any("meetings" in f["reason"] for f in flags)


def test_tidy_fixes_format_and_never_touches_a_fact():
    text = ("- I used ANSYS 2019 R1 for the model.\n2. I checked version 2.4 results at 3.5 mm.\n\n"
            "[FIGURE 2: Stress plot taken on 12 March 2021. Source: a.png]\nFigure 3: Mesh, March 2021")
    got = draft._tidy("pea", text)
    assert got == ("I used ANSYS for the model.\nI checked results at 3.5 mm.\n\n"
                   "[FIGURE 2: Stress plot. Source: a.png]\nFigure 3: Mesh")
    assert draft._tidy("intro", "The study used ANSYS 2019.") == "The study used ANSYS 2019."  # G6 is for design text
    for note in ("[FIGURE 2: Stress plot 12/03/2021]", "[FIGURE 2: Plot saved 2021-03-12]",
                 "Figure 3: Mesh generated on March 2021"):
        assert not rules._DATE.search(draft._tidy("pea", note))
    assert draft._tidy("pea", "[MISSING: the date]") == "[MISSING: the date]"


def test_facts_used_means_the_section_is_short_only_because_facts_are_few():
    fl = {"standards": ["IS 1608", "ISO 6892-1"]}
    assert draft._facts_used("codes", "I followed IS 1608 and ISO 6892-1.", fl)
    assert not draft._facts_used("codes", "I followed IS 1608.", fl)
    assert not draft._facts_used("codes", "I followed nothing.", {"standards": []})  # no facts: a blank is the answer


def test_flags_are_ranked_and_capped(cid):
    put(cid, 1, FULL)
    draft.draft_ce(cid, 1)
    outline.save_text(cid, 1, "creative", "I tested 37 specimens. [MISSING: the grip drawing]")
    outline.save_text(cid, 1, "intro", "")
    flags = draft.review_flags(cid, 1)
    assert flags["intro"] == [{"level": "critical", "reason": "Not drafted yet"}]
    got = flags["creative"]
    assert [f["level"] for f in got] == sorted((f["level"] for f in got), key=draft.LEVELS.index)
    assert got[0]["level"] == "critical" and "37" in got[0]["reason"]
    assert got[1] == {"level": "high", "reason": "Missing: the grip drawing"} and len(got) <= 3
    assert all(set(f) == {"level", "reason"} and f["level"] in draft.LEVELS for v in flags.values() for f in v)


@pytest.mark.mech
def test_a_section_short_only_because_facts_are_few_gets_no_length_flag(cid):
    put(cid, 1, FULL)
    draft.draft_ce(cid, 1)
    short = ("I used CAD software and FEA software. I Designed the specimen, then Ran the analysis and followed "
             "IS 1608 and ISO 6892-1.\n\nI saw that Stress below yield and Strain matched test.")
    outline.save_text(cid, 1, "pea", short)
    assert draft._facts_used("pea", short, FULL["fields"])
    reasons = " ".join(f["reason"].lower() for f in draft.review_flags(cid, 1).get("pea", []))
    assert "at least 150" not in reasons  # short, but every fact is in it: padding is not the fix
    outline.save_text(cid, 1, "pea", "I used CAD software.")  # facts left out: the length flag stays, as low
    low = [f for f in draft.review_flags(cid, 1)["pea"] if "at least 150" in f["reason"]]
    assert low and low[0]["level"] == "low"


def test_review_roundtrip(cid):
    put(cid, 1, FULL)
    draft.draft_ce(cid, 1)
    assert draft.sections_reviewed(cid, 1) == {}
    got = draft.mark_reviewed(cid, 1, "intro", "Test Client One")
    assert got["intro"]["by"] == "Test Client One" and got["intro"]["at"]
    assert draft.sections_reviewed(cid, 1) == got and draft.sections_reviewed(cid, 2) == {}
    draft.mark_reviewed(cid, 1, "pea", "Test Client One")
    with pytest.raises(ValueError):
        draft.mark_reviewed(cid, 1, "nope", "x")
    with pytest.raises(ValueError):
        draft.mark_reviewed(cid, 1, "intro", "  ")
    draft.draft_ce(cid, 1)  # nothing rewritten: ticks stay
    assert set(draft.sections_reviewed(cid, 1)) == {"intro", "pea"}
    before = {k: outline.load_text(cid, 1, k) for k in ("intro", "pea")}
    draft.draft_ce(cid, 1, overwrite=True)
    assert set(draft.sections_reviewed(cid, 1)) == set(before)
    assert before == {k: outline.load_text(cid, 1, k) for k in before}


def test_missing_section_from_model_becomes_marker(cid, monkeypatch):
    put(cid, 1, FULL)
    monkeypatch.setattr(llm, "call", lambda *a, **k: {"sections": {"intro": "Only this.", "pea": ["a", "b"]}})
    r = draft.draft_ce(cid, 1)
    assert r["sections"]["intro"] == "Only this." and r["sections"]["pea"] == "a\n\nb"
    assert "[MISSING:" in r["sections"]["duties"] and "duties" in r["thin"]
    assert r["sections"]["codes"] == "[MISSING: the codes or standards you followed (optional)]"


def test_needs_project_and_attestation(cid):
    put(cid, 1, FULL, attest=False)
    with pytest.raises(PermissionError):
        draft.draft_ce(cid, 1)
    assert outline.load_text(cid, 1, "intro") == ""
    projects.assign(cid, {1: "", 2: "", 3: ""})
    with pytest.raises(ValueError):
        draft.draft_ce(cid, 1)


def test_draft_all_skips_and_survives_failure(cid, monkeypatch):
    put(cid, 1, FULL)
    put(cid, 2, FULL)  # CE 3 has no facts
    calls, msgs = [], []
    real = llm.call

    def flaky(step, prompt, **kw):
        calls.append(step)
        if step == "draft" and calls.count("draft") == 1:  # the reasoning step may fail alone, see test_reasoning
            raise RuntimeError("model overloaded")
        return real(step, prompt, **kw)

    monkeypatch.setattr(llm, "call", flaky)
    res = draft.draft_all(cid, on_progress=msgs.append)
    assert res[1]["ok"] is False and "overloaded" in res[1]["error"]
    assert res[2]["ok"] is True and list(res[2]["sections"]) == KEYS
    assert res[3]["ok"] is False and "no project or no facts" in res[3]["skipped"]
    assert "Drafting Career Episode 1 of 3" in msgs and "Drafting Career Episode 2 of 3" in msgs
    assert not any("Career Episode 3 of 3" in m for m in msgs)
    assert outline.load_text(cid, 1, "intro") == "" and outline.load_text(cid, 2, "intro")


def test_suggest_sources_searches_and_saves_nothing(cid, monkeypatch):
    put(cid, 1, FULL)
    asked = {}

    def fake(query, limit=8):
        asked.update(query=query, limit=limit)
        return [{"title": "A paper", "authors": "A B", "year": 2020, "doi": "10.1/x", "url": "", "oa_pdf": ""}]

    monkeypatch.setattr(sources, "search_papers", fake)
    got = draft.suggest_sources(cid, 1)
    assert got[0]["title"] == "A paper" and asked["limit"] == 4
    assert "Tensile test of a specimen" in asked["query"] and "CAD software" in asked["query"]
    draft.suggest_sources(cid, 1, limit=2)
    assert asked["limit"] == 2
    assert sources.list_sources(cid) == []
    put(cid, 2, {"fields": {**FULL["fields"], "tools": []}})
    draft.suggest_sources(cid, 2)
    assert "IS 1608" in asked["query"]  # no tools: first standard
    put(cid, 3, EMPTY)
    projects.assign(cid, {1: "", 2: "", 3: ""})
    assert draft.suggest_sources(cid, 3) == []
