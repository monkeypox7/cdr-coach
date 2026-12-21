"""Engineering reasoning: links kept only when the Fact Sheet backs them, a gap instead of a guessed reason, the saved
result, and the draft. Offline mock mode, temp DB, synthetic fake client only."""
import pytest

from core import db, draft, facts, llm, projects, reasoning

SHEET = {"fields": {
    "title": "Tensile test of a specimen", "location": "Sample Institute, City", "duration": "Jan 2020 - Jun 2020",
    "role": "Student designer", "team": "solo", "organisation": "Sample Institute of Technology",
    "tools": ["CAD software"],
    "parameters": ["Gauge length 50 mm because the machine grip needs 20 mm each side", "Fillet radius 6 mm"],
    "steps": ["Designed the specimen", "Ran the analysis"], "results": ["Peak stress 180 MPa", "Yield strength 250 MPa"],
    "creative_idea": "a tapered grip",
    "problems": ["Problem: mesh failed | Cause: sharp edge | Fix: added fillet"],
    "standards": ["IS 1608", "ISO 6892-1"]},
    "qa": [{"q": "Why 50 mm?", "a": "The grip needs 20 mm each side"}, {"q": "Unanswered?", "a": ""}]}
POOL = reasoning._pool(SHEET["fields"], SHEET["qa"])


def link(**kw):
    return {"section": "problems", "kind": "cause_effect", "basis": "derived",
            "text": "I removed the sharp edge by adding a fillet, so the mesh ran.",
            "evidence": ["sharp edge", "added fillet"], **kw}


def gap(**kw):
    return {"section": "pea", "missing": "why you chose Fillet radius 6 mm", **kw}


def kept(links=(), gaps=()):
    return reasoning.clean({"links": list(links), "gaps": list(gaps)}, POOL)


# ---------- clean: pure ----------

def test_link_with_quotes_from_the_sheet_is_kept():
    stated = link(section="pea", kind="choice", basis="stated", evidence=[
        "Gauge length 50 mm because the machine grip needs 20 mm each side"],
        text="I chose a 50 mm gauge length because the machine grip needs 20 mm each side.")
    codes = link(section="codes", kind="check", evidence=["IS 1608", "ISO 6892-1"],
                 text="I followed IS 1608 and ISO 6892-1 for the test method.")
    assert kept([link(), stated, codes])["links"] == [link(), stated, codes]


@pytest.mark.parametrize("bad", [
    link(evidence=["sharp edge", "welded plate"]),  # a quote the sheet does not hold
    link(evidence=["sharp edge"]),  # a derived link joins two facts
    link(evidence=[]),
    link(evidence=["sharp edge", "sharp edge"]),  # one fact twice is still one fact
    link(text="I added a fillet, giving a safety factor of 1.4."),  # a number the quotes lack
    link(section="codes", evidence=["IS 1608", "ISO 6892-1"], text="I followed ISO 9001 here."),  # a code they lack
    link(section="intro"), link(kind="guess"), link(basis="invented"), link(text="  "),
])
def test_unbacked_link_is_dropped(bad):
    assert kept([bad])["links"] == []


def test_quotes_ignore_case_and_punctuation_and_links_are_not_repeated():
    sloppy = link(evidence=["Sharp EDGE.", "added  fillet"])
    assert kept([sloppy, sloppy, link()])["links"] == [sloppy]
    same = [link(text=f"I removed the sharp edge, case {c}.") for c in "abcd"]
    assert len(kept(same)["links"]) == reasoning.MAX_LINKS


def test_gaps_one_per_section_and_no_invented_number():
    got = kept(gaps=[gap(), gap(missing="why you chose the radius"), gap(section="codes", missing="which clause of IS 1608 you used"),
                     gap(section="intro"), gap(section="creative", missing="why you chose 75 mm"),
                     gap(section="problems", missing=" "), gap(section="creative", missing="x" * 200)])["gaps"]
    assert got == [gap(), gap(section="codes", missing="which clause of IS 1608 you used")]


def test_clean_survives_junk():
    for junk in (None, "text", [], {"links": "x", "gaps": 3}, {"links": [None, 5, {"section": "pea"}], "gaps": [None]}):
        assert reasoning.clean(junk, POOL) == {"links": [], "gaps": []}


# ---------- build: saved, offline, failure ----------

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
    facts.save_facts(c, 1, SHEET)
    facts.attest(c, 1, "Test Client One")
    return c


def counter(monkeypatch, fake=None):
    """{step: calls}; `fake(step, prompt, **kw)` may answer a step, else the real (mock mode) call runs."""
    seen, real = {}, llm.call

    def call(step, prompt, **kw):
        seen[step] = seen.get(step, 0) + 1
        seen["prompt:" + step] = prompt
        got = fake(step, prompt, **kw) if fake else None
        return real(step, prompt, **kw) if got is None else got

    monkeypatch.setattr(llm, "call", call)
    return seen


def test_offline_asks_instead_of_inventing(cid):
    r = reasoning.build(cid, 1, facts.get_facts(cid, 1))
    assert r["links"] == []  # the reasons themselves need the model
    assert r["gaps"] == [
        {"section": "pea", "missing": "why you chose Fillet radius 6 mm"},  # the first value with no reason given
        {"section": "creative", "missing": "why a tapered grip works better than the usual way"},
        {"section": "codes", "missing": "which requirement of IS 1608 you applied and what it decided"}]


def test_same_facts_are_not_paid_for_twice(cid, monkeypatch):
    seen = counter(monkeypatch)
    f = facts.get_facts(cid, 1)
    first = reasoning.build(cid, 1, f)
    assert reasoning.build(cid, 1, f) == first and seen["reasoning"] == 1
    assert db.kv_get(cid, "reasoning:1")["gaps"] == first["gaps"]
    f["fields"]["steps"].append("Wrote the report")  # new facts: asked again
    reasoning.build(cid, 1, f)
    assert seen["reasoning"] == 2


def test_no_facts_no_call(cid, monkeypatch):
    seen = counter(monkeypatch)
    empty = facts.empty_facts()
    assert reasoning.build(cid, 1, empty) == {"links": [], "gaps": []} and "reasoning" not in seen


def test_model_answer_is_checked_and_saved(cid, monkeypatch):
    good, bad = link(), link(evidence=["sharp edge", "welded plate"], text="I welded a plate over the edge.")
    seen = counter(monkeypatch, lambda step, p, **kw: {"links": [good, bad], "gaps": [gap()]} if step == "reasoning" else None)
    r = reasoning.build(cid, 1, facts.get_facts(cid, 1))
    assert r == {"links": [good], "gaps": [gap()]} and db.kv_get(cid, "reasoning:1")["links"] == [good]
    p = seen["prompt:reasoning"]
    assert "Gauge length 50 mm" in p and "The grip needs 20 mm each side" in p and "Unanswered?" not in p


def test_a_failed_call_never_stops_the_draft(cid, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("model busy")

    monkeypatch.setattr(llm, "call", boom)
    assert reasoning.build(cid, 1, facts.get_facts(cid, 1)) == {"links": [], "gaps": []}
    assert db.kv_get(cid, "reasoning:1") is None  # not saved, so the next run asks again


def test_system_text_is_plain_ascii_and_keeps_the_boundary():
    assert reasoning.SYSTEM.isascii()
    for need in ("exact quotes", "Never add a reason", "do not do arithmetic", "gap"):
        assert need in reasoning.SYSTEM, need


# ---------- the draft ----------

@pytest.mark.mech
def test_draft_prompt_carries_checked_reasoning_and_the_blanks(cid, monkeypatch):
    seen = counter(monkeypatch, lambda step, p, **kw: {"links": [link()], "gaps": [gap(), gap(section="codes",
                   missing="which clause of IS 1608 you used")]} if step == "reasoning" else None)
    draft.draft_ce(cid, 1)
    p = seen["prompt:draft"]
    assert "ENGINEERING REASONING" in p and "- [problems] I removed the sharp edge by adding a fillet, so the mesh ran." in p
    assert "REASONS THE CLIENT STILL MUST GIVE" in p
    assert "- [pea] [MISSING: why you chose Fillet radius 6 mm]" in p
    assert "- [codes] [MISSING: which clause of IS 1608 you used]" not in p
    for need in ("ENGINEERING REASONING", "never add a reason"):
        assert need in draft.SYSTEM, need
    assert draft.SYSTEM.isascii()


def test_prompt_only_lists_reasoning_for_sections_being_written(cid):
    f = facts.get_facts(cid, 1)
    r = {"links": [link(), link(section="pea", text="I chose 50 mm.", evidence=["50 mm", "20 mm"])], "gaps": [gap()]}
    p = draft._prompt(["problems"], projects.for_ce(cid, 1), f, {}, [], [], r)
    assert "I removed the sharp edge" in p and "I chose 50 mm." not in p and "Fillet radius 6 mm]" not in p
    none = draft._prompt(["problems"], projects.for_ce(cid, 1), f, {}, [], [], {"links": [], "gaps": []})
    assert "ENGINEERING REASONING" not in none and "STILL MUST GIVE" not in none


@pytest.mark.mech
def test_offline_draft_shows_each_missing_reason_as_a_review_flag(cid):
    r = draft.draft_ce(cid, 1)["sections"]
    assert "[MISSING: why you chose Fillet radius 6 mm]" in r["pea"]
    assert "[MISSING:" not in r["codes"] + r["creative"]
    flags = draft.review_flags(cid, 1)
    assert {"level": "high", "reason": "Missing: why you chose Fillet radius 6 mm"} in flags["pea"]
    assert all(not x["reason"].startswith("Missing:") for x in flags.get("codes", []))


# ---------- no ask where the facts already answer ----------

def sheet(**fields):
    return {"fields": {**SHEET["fields"], **fields}, "qa": SHEET["qa"]}


def test_no_ask_when_the_facts_already_give_the_reason(cid):
    done = sheet(parameters=["Gauge length 50 mm because the machine grip needs 20 mm each side",
                             "Fillet radius 6 mm to avoid a stress peak"],
                 creative_idea="a tapered grip, so that the specimen did not slip",
                 steps=["Designed the specimen to IS 1608", "Checked the results against ISO 6892-1"])
    assert reasoning.build(cid, 1, facts.save_facts(cid, 1, done)) == {"links": [], "gaps": []}


def test_a_standard_is_answered_by_words_beside_it_or_by_a_step_naming_it(cid):
    beside = sheet(standards=["IS 1608 for the specimen shape and test speed", "ISO 6892-1"])
    gaps = reasoning.build(cid, 1, facts.save_facts(cid, 1, beside))["gaps"]
    assert [g["missing"] for g in gaps if g["section"] == "codes"] == [
        "which requirement of ISO 6892-1 you applied and what it decided"]  # only the one not explained
    named = sheet(steps=["Designed the specimen to IS 1608"])
    gaps = reasoning.build(cid, 1, facts.save_facts(cid, 1, named))["gaps"]
    assert [g["missing"] for g in gaps if g["section"] == "codes"] == [
        "which requirement of ISO 6892-1 you applied and what it decided"]
    assert not reasoning._applied("IS 1608", reasoning._norm("this 1608 is not it"))  # a whole word, not a part of one


def test_a_model_ask_is_dropped_for_a_section_the_facts_answer(cid, monkeypatch):
    done = sheet(parameters=["Gauge length 50 mm because the machine grip needs 20 mm each side"],
                 creative_idea="a tapered grip, so that the specimen did not slip")
    ask = [gap(), gap(section="creative", missing="why a tapered grip works better"),
           gap(section="codes", missing="which clause of IS 1608 you used")]
    counter(monkeypatch, lambda step, p, **kw: {"links": [], "gaps": ask} if step == "reasoning" else None)
    got = reasoning.build(cid, 1, facts.save_facts(cid, 1, done))
    assert got["gaps"] == [gap(section="codes", missing="which clause of IS 1608 you used")]
