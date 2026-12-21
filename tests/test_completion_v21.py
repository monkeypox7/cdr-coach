import copy

import pytest
from docx import Document

from core import completion, db, draft, export, extract, facts, facts_fill, figures, llm, outline, pipeline, projects, verify


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    cid = db.create_case("TS-2110")
    p = projects.add_manual_candidate(cid, "Pump design", "Client design", "Applicant described it", "academic")
    projects.assign(cid, {1: p["id"]})
    facts.attest(cid, 1, "Applicant")
    return cid


def test_simple_completion_groups_fields_preserves_every_other_character_and_can_undo(cid, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("Simple completion must be free of model calls")
    monkeypatch.setattr(llm, "call", unexpected)
    one = "My own text.\n\nAt [MISSING: location].  Keep 25 mm."
    two = "Also in [MISSING: location].\n\n[FIGURE 2: Photo]"
    outline.save_text(cid, 1, "intro", one)
    outline.save_text(cid, 1, "summary", two)
    outline.save_text(cid, 1, "duties", "Applicant's own text.")
    draft.mark_reviewed(cid, 1, "duties", "Applicant")
    [item] = completion.gaps(cid, 1)
    assert len(item["targets"]) == 2
    proposal = completion.propose(cid, 1, {item["id"]: "Test City"})
    assert outline.load_text(cid, 1, "intro") == one  # reject by dropping the proposed edits
    assert not facts.get_facts(cid, 1)["qa"]
    completion.apply(cid, 1, proposal)
    assert outline.load_text(cid, 1, "intro") == one.replace("[MISSING: location]", "Test City")
    assert outline.load_text(cid, 1, "summary") == two.replace("[MISSING: location]", "Test City")
    assert not completion.gaps(cid, 1)
    assert facts.get_facts(cid, 1)["fields"]["location"] == "Test City"
    assert "duties" in draft.sections_reviewed(cid, 1)
    with pytest.raises(ValueError):
        completion.apply(cid, 1, proposal)
    completion.undo(cid, 1)
    assert outline.load_text(cid, 1, "intro") == one
    assert not facts.get_facts(cid, 1)["qa"]


def test_batch_is_local_and_rejects_added_claims_or_failed_generation(cid, monkeypatch):
    a = "The pump failed. [MISSING: root cause]"
    b = "I checked the rig. [MISSING: verification method]"
    outline.save_text(cid, 1, "problems", a)
    outline.save_text(cid, 1, "pea", b)
    outline.save_text(cid, 1, "summary", "Unrelated applicant text.")
    items = completion.gaps(cid, 1)
    answers = {item["id"]: "I checked the inlet." for item in items}
    calls = []

    def mock(step, prompt, **kw):
        calls.append(step)
        assert "Unrelated applicant text" not in prompt
        return kw["mock"]

    monkeypatch.setattr(llm, "call", mock)
    proposal = completion.propose(cid, 1, answers)
    assert calls == ["complete_missing"] and len(proposal["items"]) == 2
    for output in (None, {"replacements": [{"id": i, "text": "I checked 50 inlets."} for i in answers]}):
        monkeypatch.setattr(llm, "call", lambda *a, **kw: output)
        with pytest.raises(ValueError):
            completion.propose(cid, 1, answers)
        assert outline.load_text(cid, 1, "problems") == a and outline.load_text(cid, 1, "pea") == b
    completion.apply(cid, 1, proposal)
    assert outline.load_text(cid, 1, "summary") == "Unrelated applicant text."


def test_stale_and_forged_spans_rejected_and_ambiguous_labels_stay_separate(cid):
    original = "Pump failure: [MISSING: root cause]. Filter failure: [MISSING: root cause]."
    outline.save_text(cid, 1, "problems", original)
    first, second = completion.gaps(cid, 1)
    assert first["id"] != second["id"]
    proposal = completion.propose(cid, 1, {first["id"]: "A blocked intake"})
    wrong = copy.deepcopy(proposal)
    wrong["items"][0]["targets"][0]["start"] = 0
    with pytest.raises(ValueError, match="spans changed"):
        completion.apply(cid, 1, wrong)
    outline.save_text(cid, 1, "problems", original + " Applicant edit.")
    with pytest.raises(ValueError):
        completion.apply(cid, 1, proposal)
    assert outline.load_text(cid, 1, "problems").endswith(" Applicant edit.")


def test_optional_omission_requires_explicit_selection_and_keeps_required_marks(cid, monkeypatch):
    monkeypatch.setattr(llm, "call", lambda *a, **k: pytest.fail("Optional omission must not call the model"))
    outline.save_text(cid, 1, "codes", "I applied the documented standard. [MISSING: one more standard]")
    outline.save_text(cid, 1, "intro", "I worked at [MISSING: location].")
    required, optional = completion.gaps(cid, 1)
    assert not required["optional"] and optional["optional"]
    with pytest.raises(ValueError):
        completion.propose(cid, 1, {required["id"]: ""}, omit=[required["id"]])
    result = completion.propose(cid, 1, {optional["id"]: ""}, omit=[optional["id"]])
    completion.apply(cid, 1, result)
    assert outline.load_text(cid, 1, "codes") == "I applied the documented standard. "
    assert "[MISSING: location]" in outline.load_text(cid, 1, "intro")


def test_final_export_blocks_gaps_and_factual_flags_after_review_and_omits_optional_figure(cid, monkeypatch):
    from core import templates

    for s in templates.SECTIONS:
        outline.save_text(cid, 1, s["key"], "My own project description.")
    outline.save_text(cid, 1, "intro", "I worked at [MISSING: location].")
    outline.save_text(cid, 1, "pea", "I found that 12 + 8 = 21.\n\n[FIGURE 1: optional pump photo]")
    for s in templates.SECTIONS:
        draft.mark_reviewed(cid, 1, s["key"], "Applicant")
    assert any("does not work out" in r["reason"] for r in draft.review_flags(cid, 1)["pea"])
    with pytest.raises(ValueError, match="Resolve missing information"):
        export.export_ce(cid, 1, clean=True)
    working = Document(export.export_ce(cid, 1, reviewed=True))
    assert any("[MISSING:" in p.text for p in working.paragraphs)
    outline.save_text(cid, 1, "intro", "I worked in Test City.")
    outline.save_text(cid, 1, "pea", "See Figure 3.\n\n[FIGURE 1: optional pump photo]\n\n[FIGURE 3: verified drawing]")
    monkeypatch.setattr(figures, "picture", lambda info: (b"test", ".png"))
    monkeypatch.setattr(export, "_add_figure", lambda d, lead, n, info, pic: d.add_paragraph(f"{lead}Figure {n}: drawing"))
    db.kv_set(cid, "figures:1", {"3": {"file": "drawing.png"}})
    for key in ("intro", "pea"):
        draft.mark_reviewed(cid, 1, key, "Applicant")
    final = Document(export.export_ce(cid, 1, clean=True))
    body = "\n".join(p.text for p in final.paragraphs)
    assert "See Figure 1." in body and "Figure 1: drawing" in body
    assert "optional pump photo" not in body and "Read and confirmed" not in body and "REVIEW REQUIRED" not in body
    assert db.kv_get(cid, "finalised:1")["pea"]


def test_review_scoped_to_relevant_evidence(cid):
    p = projects.for_ce(cid, 1)
    outline.save_text(cid, 1, "pea", "I measured the discharge pressure.")
    outline.save_text(cid, 1, "intro", "I worked in Test City.")
    for k in ("pea", "intro"):
        draft.mark_reviewed(cid, 1, k, "Applicant")
    db.kv_set(cid, "evidence:1", {"project_id": p["id"], "files": [
        {"file": "pump.txt", "text": "I measured the discharge pressure as 25 kPa."}]})
    assert set(draft.sections_reviewed(cid, 1)) == {"intro"}
    assert outline.load_text(cid, 1, "pea") == "I measured the discharge pressure."


def test_gap_suggests_the_clients_own_evidence_but_only_the_applicant_can_confirm_it(cid):
    p = projects.for_ce(cid, 1)
    outline.save_text(cid, 1, "problems", "The pump failed. [MISSING: root cause]")
    [none] = completion.gaps(cid, 1)
    assert none["suggestion"] == ""  # no evidence saved: nothing to suggest
    db.kv_set(cid, "evidence:1", {"project_id": p["id"], "files": [
        {"file": "report.txt", "text": "- The root cause was sand in the intake water.\nThe bench was painted blue."},
        {"file": "scan.pdf", "unverified": True, "text": "Root cause: OCR guess"}]})
    [gap] = completion.gaps(cid, 1)
    assert gap["suggestion"] == "The root cause was sand in the intake water."  # best verified line, no bullet, no OCR
    assert gap["answer"] == "" and "[MISSING: root cause]" in outline.load_text(cid, 1, "problems")  # nothing written yet
    # the applicant edits the suggestion; the edit, not the suggestion, is what goes into the draft
    proposal = completion.propose(cid, 1, {gap["id"]: "Sand in the intake water blocked the inlet."}, polish=False)
    completion.apply(cid, 1, proposal)
    assert outline.load_text(cid, 1, "problems") == "The pump failed. Sand in the intake water blocked the inlet."


def test_no_suggestion_when_evidence_conflicts_or_a_fact_is_already_known(cid):
    p = projects.for_ce(cid, 1)
    outline.save_text(cid, 1, "intro", "I worked at [MISSING: location].")
    db.kv_set(cid, "evidence:1", {"project_id": p["id"], "files": [
        {"file": "a.txt", "text": "Location: Test City"}, {"file": "b.txt", "text": "Location: Other Town"}]})
    [gap] = completion.gaps(cid, 1)
    assert gap["status"] == "Conflicting evidence" and gap["suggestion"] == ""
    db.kv_set(cid, "evidence:1", {"project_id": p["id"], "files": [{"file": "a.txt", "text": "Location: Test City"}]})
    [gap] = completion.gaps(cid, 1)
    assert gap["suggestion"] == "Test City"  # "Label: value" evidence gives the bare value
    f = facts.get_facts(cid, 1)
    f["fields"]["location"] = "Known Place"
    facts.save_facts(cid, 1, f)
    [gap] = completion.gaps(cid, 1)
    assert gap["answer"] == "Known Place" and gap["suggestion"] == ""  # a saved answer is never replaced by a suggestion


def test_native_and_recovered_pages_keep_provenance_and_do_not_auto_verify_ocr(cid, monkeypatch):
    file = db.add_file(cid, "project", "mixed.pdf", b"synthetic PDF placeholder")
    p = projects.add_manual_candidate(cid, "Mixed pump", "Client project", "Original file", "own_file", file_id=file["id"])
    projects.assign(cid, {1: p["id"]})
    monkeypatch.setattr(extract, "pdf_evidence", lambda p: (["Location: Native Test City", "", ""], [2, 3],
                                                           {3: "Conclusion: Discharge pressure was 456 kPa"}))
    def mock(*args, **kw):
        return {"location": "Native Test City", "results": ["Discharge pressure was 456 kPa"], "quotes": [
            {"field": "location", "quote": "Location: Native Test City"},
            {"field": "results", "quote": "Discharge pressure was 456 kPa"}]}
    monkeypatch.setattr(llm, "call", mock)
    facts_fill.fill_facts(cid, 1)
    assert facts.get_facts(cid, 1)["fields"]["location"] == "Native Test City"
    assert not facts.get_facts(cid, 1)["fields"]["results"]
    assert "456 kPa" in facts_fill.evidence_text(cid, 1) and "456 kPa" not in facts_fill.evidence_text(cid, 1, True)
    rep = facts_fill.read_report(cid, 1)
    assert rep["files"][0]["unread_pages"] == [2] and "awaiting confirmation" in rep["summary"]


def test_known_fact_and_single_challenge_do_not_invent_missing_questions(cid):
    f = facts.get_facts(cid, 1)
    f["fields"].update(location="Test City", team="solo", problems=[facts.join_problem("A seal leaked", "", "Replaced it")],
                       standards=["ISO 9001"])
    f = facts.save_facts(cid, 1, f)
    assert completion.restore_known("In [MISSING: location].", f) == "In Test City."
    t = draft._mock_sections(f["fields"], "Test Lab")
    assert not t["team"] and "Replaced it" in t["problems"] and "[MISSING" not in t["problems"] + t["codes"]


def test_number_and_quantity_context_remain_required(cid):
    p = projects.for_ce(cid, 1)
    db.kv_set(cid, "evidence:1", {"project_id": p["id"], "files": [{"file": "test.txt", "text":
        "The load was 10 kN and the discharge pressure was 20 kPa."}]})
    f = facts.get_facts(cid, 1)
    assert not draft._claim_findings(cid, f, p, {"pea": "The load was 10 kN and the discharge pressure was 20 kPa."})
    assert not draft._claim_findings(cid, f, p, {"pea": "I recorded a load of 10 kN."})
    f["fields"]["results"] = ["Load 10 kN and discharge pressure 20 kPa"]
    claims = draft._claim_findings(cid, f, p, {"pea": "The load was 20 kN and the discharge pressure was 10 kPa."})
    assert any(c["rule_id"] == "D-QUANTITY" for c in claims)


def test_what_the_clients_own_files_state_is_not_flagged_as_invented(cid):
    p = projects.for_ce(cid, 1)
    db.kv_set(cid, "evidence:1", {"project_id": p["id"], "files": [{"file": "report.txt", "text":
        "The test bench ran 7342 hours before the seal leaked. The specimen slipped 4 mm at 9 kN. The load was 10 kN. "
        "We met every Monday for 45 minutes. I used MATLAB for the plots."}]})
    f = facts.get_facts(cid, 1)

    def rules_of(text):
        return {c["rule_id"] for c in draft._claim_findings(cid, f, p, {"team": text})}

    # numbers, software and a meeting the evidence states are the client's own, however they are reworded
    assert not rules_of("I recorded 7342 hours. The specimen slipped at an applied load of 9 kN. "
                        "I chaired weekly meetings and plotted the results in MATLAB.") & {"D-NUM", "D-QUANTITY", "D-EXP", "D-TOOL"}
    # what no file states is still flagged
    assert {"D-NUM", "D-EXP", "D-TOOL"} <= rules_of("I recorded 8100 hours and ran a site visit. I used ANSYS.")
    assert "D-QUANTITY" in rules_of("The load was 55 kN.")


def test_transcript_only_without_details_writes_blank_skeleton_and_project_details_fill_it(cid, monkeypatch):
    plist = projects.load(cid)
    plist[0]["transcript_only"] = True
    db.kv_set(cid, "projects", plist)
    db.add_file(cid, "resume", "cv.txt", b"Synthetic CV")
    db.add_file(cid, "transcript", "transcript.txt", b"Synthetic subject")
    monkeypatch.setattr(pipeline, "analyze", lambda *a, **kw: {"errors": [], "candidates": 1})
    tasks, real = [], draft.llm.call
    monkeypatch.setattr(draft.llm, "call", lambda task, *a, **kw: (tasks.append(task), real(task, *a, **kw))[1])
    result = pipeline.generate_all(cid, "Role: Other project\nSteps: Other project", "Applicant")
    assert result[1]["ok"] and "draft" not in tasks  # blanks only: no model call, nothing to invent from
    texts = {k: outline.load_text(cid, 1, k) for k in draft.KEYS}
    assert all("[MISSING" in t for t in texts.values()), "every heading is written and flagged, none is empty"
    assert "Other project" not in " ".join(texts.values()) and "[FIGURE" not in " ".join(texts.values())
    assert set(draft.review_flags(cid, 1)) == set(draft.KEYS)
    result = pipeline.generate_all(cid, "CE 1 project details:\nTitle: My pump\nRole: Tester\nSteps: I ran the test", "Applicant")
    assert result[1]["ok"] and "My pump" in outline.load_text(cid, 1, "intro")


@pytest.mark.mech
def test_optional_sections_are_never_left_empty_and_can_be_omitted(cid):
    f = facts.get_facts(cid, 1)
    f["fields"].update(title="My pump", role="Tester", steps=["I ran the test"], team="solo")
    facts.save_facts(cid, 1, f)
    draft.draft_ce(cid, 1, overwrite=True)
    texts = {k: outline.load_text(cid, 1, k) for k in draft.KEYS}
    assert all(t.strip() for t in texts.values())
    assert texts["team"] == draft._SOLO
    assert "[MISSING: the codes or standards you followed (optional)]" in texts["codes"]
    gap = next(g for g in completion.gaps(cid, 1) if g["question"].endswith("(optional)") and "codes" in g["question"])
    assert gap["optional"] and gap["status"] == "Optional and unavailable"
    done = completion.apply(cid, 1, completion.propose(cid, 1, {gap["id"]: ""}, omit={gap["id"]}))
    assert done["codes"][1] == "" and not outline.load_text(cid, 1, "codes").strip()


def _filled_docx(cid, tmp_path):
    """The reviewed-style marked Word file of CE 1, with the client's answer typed over the blank in the Objectives."""
    for key, text in {"intro": "This career episode describes a pump.", "objectives": "The main objective was a [MISSING: aim].\nSecond line.",
                      "pea": "I tested it.\n\n[FIGURE 1: Pump photo. Source: pump.png]"}.items():
        outline.save_text(cid, 1, key, text)
    doc = Document(export.export_ce(cid, 1))
    for par in doc.paragraphs:
        for run in par.runs:
            run.text = run.text.replace("[MISSING: aim]", "to size the pump")
    path = tmp_path / "initial_ce1.docx"
    doc.save(path)
    return path


def test_drafted_ce_report_becomes_the_saved_text_once_and_is_kept_as_the_clients_own(cid, tmp_path):
    from core import import_draft
    path = _filled_docx(cid, tmp_path)
    ce, secs = import_draft.parse(path)
    assert ce == 1 and secs["intro"] == "This career episode describes a pump."
    assert secs["objectives"] == "The main objective was a to size the pump.\nSecond line."
    assert "REVIEW REQUIRED" not in " ".join(secs.values()) and not any(t.startswith("1. ") for t in secs.values())
    other = db.create_case("TS-2111")
    db.add_file(other, "project", "supporting.docx", path.read_bytes())
    assert import_draft.import_drafts(other) == {}  # the supporting-documents box is never read as a drafted CE report
    db.add_file(other, "draft", "my_pump_report.docx", path.read_bytes())
    pinned = import_draft.import_drafts(other)
    assert list(pinned) == [1] and outline.load_text(other, 1, "intro") == "This career episode describes a pump."
    assert draft.untracked(other, 1) == [] and not draft.sections_reviewed(other, 1)
    outline.save_text(other, 1, "intro", "Applicant changed this later.")
    assert import_draft.import_drafts(other) == pinned  # same file: nothing is imported twice
    assert outline.load_text(other, 1, "intro") == "Applicant changed this later."


def test_drafted_reports_take_their_number_from_the_file_and_stay_that_ce_through_generate(cid, tmp_path):
    from core import import_draft
    path = _filled_docx(cid, tmp_path)
    case = db.create_case("TS-2112")
    for slot, name in extract.DEMO_FILES:
        if slot in ("transcript", "resume"):
            db.add_file(case, slot, name, (db.ROOT / "tests" / "fixtures" / name).read_bytes())
    for name, title in (("third.docx", "Career Episode 3"), ("notes_CE2.docx", "My report")):  # the number from the first line / from the file name
        doc = Document(path)
        doc.paragraphs[[p.text for p in doc.paragraphs].index("Career Episode 1")].runs[0].text = title
        doc.save(tmp_path / name)
        db.add_file(case, "draft", name, (tmp_path / name).read_bytes())
    pinned = import_draft.import_drafts(case)
    assert sorted(pinned) == [2, 3]
    res = pipeline.generate_all(case, "", "Test Lead")
    for n in pinned:
        assert res[n]["ok"], res
        assert outline.load_text(case, n, "intro").startswith("This career episode describes a pump.")
        assert projects.for_ce(case, n)["evidence"][0]["file_id"] == pinned[n]
        assert "intro" in res[n]["kept_edited"]


def test_details_can_limit_the_run_to_named_career_episodes():
    r = pipeline._requested
    assert r("") == {1, 2, 3} and r("Pump project, solo.") == {1, 2, 3}
    assert r("Please generate only CE 1 report") == {1} and r("CE2 and CE 3 only") == {2, 3}
    assert r("Just Career Episode 2.") == {2} and r("skip CE 3") == {1, 2} and r("only CE 1\nand CE 2\nskip CE 2") == {1}
    assert r("CE 1 project details:\nRole: Tester") == {1, 2, 3}
