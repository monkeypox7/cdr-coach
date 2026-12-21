"""Independent checks: calculations, figure slots and references, citations, duration, the second-reader audit.
Offline mock mode, temp DB, synthetic fake client only."""
import pytest

from core import db, draft, facts, llm, outline, projects, verify

SHEET = {"fields": {
    "title": "Tensile test of a specimen", "location": "Sample Institute, City", "duration": "Jan 2020 - Jun 2020",
    "role": "Student designer", "team": "solo", "organisation": "Sample Institute of Technology",
    "tools": ["CAD software"], "parameters": ["Length chosen by me"], "steps": ["Designed the specimen"],
    "results": ["Stress below yield"], "creative_idea": "a tapered grip", "standards": ["IS 1608", "ISO 6892-1"],
    "problems": ["Problem: mesh failed | Cause: sharp edge | Fix: added fillet",
                 "Problem: slip in grip | Cause: smooth jaw | Fix: knurled jaw"]}, "qa": []}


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


def patch(monkeypatch, **edits):
    """Let the offline mock answer, then change the answer of the named steps: edits = {step: fn(out) -> out}."""
    real = llm.call

    def fake(step, prompt, **kw):
        out = real(step, prompt, **kw)
        return edits[step](out) if step in edits else out

    monkeypatch.setattr(llm, "call", fake)


def msgs(found, rule):
    return [x["message"] for x in found if x["rule_id"] == rule]


# ---------- calculations ----------

@pytest.mark.parametrize("text", [
    "The load was 12 kN + 8 kN = 20 kN in total.", "The area is 3 x 4 = 12 m2.", "That gives 1,200 / 4 = 300 units.",
    "Then 3.14 x 2.5 = 7.9 after rounding.", "Only 50 / 200 = 25% remained.", "The ratio was 10 / 3 = 3.3.",
    "Net 5 mm - 3 mm = 2 mm.", "Two terms: 2 + 3 x 4 = 14.", "Nothing to check here: 12 kN, 8 kN and 20 kN.",
    "I reduced the weight from 120 kg to 90 kg, a 25% reduction.", "I raised the factor from 1.2 to 1.5.",
    "The range ran from 5 to 10 mm and I reduced the error by 20%.", "Output grew from 2019 to 2021.",
    "I reduced the mesh size from 5 mm to 2 mm, which increased accuracy by 15%.",
    "I reduced the mass from 100 kg to 90 kg and reduced the cost by 5%.",
    "The moment M = wL^2 / 8 = 10 x 6^2 / 8 = 45 kNm.", "With a + 5 x 2 = 12 the value of a is 2.",
    "The pile capacity was 500 x 0.75 = 375 kN, a factor of 1.5 x 1.2 = 1.8 on top.",
    "I cut the weight by 25% from 120 kg to 90 kg.", "I increased the mesh density from 2 mm to 1 mm, a 50% change.",
    "I increased the mesh density from 2 mm to 1 mm, which improved accuracy by 12%.",
    "The mass went from 90 kg to 120 kg, so I added 5% margin.", "I reduced it from 120 to 90 (25% reduction).", "The result was 250 / 180 = 1.39 and 210 to 180 is 14.3%.",
])
def test_correct_calculations_are_left_alone(text):
    assert verify.calc_findings({"pea": text}) == []


@pytest.mark.parametrize("text, said", [
    ("The load was 12 + 8 = 21 kN.", "the sum is 20"), ("That is 12 x 5 = 61.", "the sum is 60"),
    ("Net 5 mm - 3 mm = 3 mm.", "the sum is 2"), ("A total of 1,200 / 4 = 310.", "the sum is 300"),
    ("I reduced the weight from 120 kg to 90 kg, a 30% reduction.", "25.0% change"),
    ("I reduced the weight by 30% from 120 kg to 90 kg.", "25.0% change"),
    ("The cost rose from 100 USD to 150 USD, a 20% increase.", "50.0% change"),
    ("The pile capacity was 500 x 0.75 = 380 kN.", "the sum is 375"),
])
def test_wrong_calculations_are_named(text, said):
    got = verify.calc_findings({"pea": text, "intro": "Nothing wrong."})
    assert [(x["section"], x["rule_id"], x["severity"]) for x in got] == [("pea", "D-CALC", "warn")]
    assert said in got[0]["message"]


# ---------- figures ----------

def test_a_reference_without_a_slot_is_found_and_slots_are_not_references():
    texts = {"pea": "Figure 3 shows the stress.\n\n[FIGURE 1: stress plot. Source: x]", "intro": "See Fig. 2 and Figure 1."}
    got = verify.figure_findings(texts)
    assert [(x["section"], x["rule_id"]) for x in got] == [("pea", "D-FIG"), ("intro", "D-FIG")]
    assert "Figure 3" in got[0]["message"] and "Figure 2" in got[1]["message"] and "Figure 1" not in got[1]["message"]
    texts["pea"] += "\n\n[FIGURE 3: result plot. Source: y]"
    texts["intro"] = "See Figure 1."
    assert verify.figure_findings(texts) == []


def test_a_made_up_source_file_becomes_to_be_chosen_and_real_ones_stay():
    own = ["mesh_run.png", "Org Chart.pdf"]
    keep = ["[FIGURE 1: mesh plot. Source: mesh_run.png]", "[FIGURE 2: chart. Source: org chart]",
            "[FIGURE 3: chart. Source: the client's own file, to be chosen]", "[FIGURE 4: plot]"]
    assert [verify.clean_sources(t, own) for t in keep] == keep
    got = verify.clean_sources("Text.\n\n[FIGURE 5: mesh plot. Source: made_up_report.pdf]\n\nMore.", own)
    assert got == "Text.\n\n[FIGURE 5: mesh plot. Source: the client's own file, to be chosen]\n\nMore."
    assert "to be chosen" in verify.clean_sources("[FIGURE 1: plot. Source: anything.png]", [])


# ---------- citations ----------

def test_only_verified_citations_pass():
    cites = ["Smith and Doe (2019)", "Lee et al. (2020)"]
    ok = {"pea": "Smith and Doe (2019) tested it; so did (Lee et al., 2020) and Smith (2019).", "intro": "No cites."}
    assert verify.citation_findings(ok, cites) == []
    got = verify.citation_findings({"pea": "Brown (2021) and (Green, 2018) agree with Smith and Doe (2019)."}, cites)
    assert [x["rule_id"] for x in got] == ["D-CITE"]
    assert "Brown (2021)" in got[0]["message"] and "Green (2018)" in got[0]["message"] and "Smith" not in got[0]["message"]
    assert verify.citation_findings({"pea": "Brown (2021)."}, [])  # no verified source at all: any citation is flagged


# ---------- duration ----------

@pytest.mark.parametrize("duration", ["Jan 2020 - Jun 2020, about 6 months", "Sep 2019 to Mar 2020 (7 months)",
                                      "January 2020 to January 2021, about 1 year", "6 months", "2020", ""])
def test_a_matching_or_undated_duration_passes(duration):
    assert verify.duration_findings({"duration": duration}) == []


@pytest.mark.parametrize("duration, said", [("Jan 2020 - Jun 2021, about 6 months", "17 to 18 months"),
                                            ("Jun 2020 - Jan 2020", "ends before it starts"),
                                            ("Jan 2020 - Jun 2020, 3 months", "5 to 6 months")])
def test_a_duration_that_does_not_add_up_is_flagged_on_the_intro(duration, said):
    got = verify.duration_findings({"duration": duration})
    assert [(x["section"], x["rule_id"]) for x in got] == [("intro", "D-DUR")] and said in got[0]["message"]


# ---------- second reader ----------

SENT = "I used ANSYS to mesh the model."
TEXTS = {"pea": f"I started the work.\n\n{SENT}  Then I stopped.", "intro": "This episode is about a test."}


def claims(*rows):
    return {"claims": [{"section": s, "sentence": t, "reason": r} for s, t, r in rows]}


def test_audit_keeps_only_sentences_that_are_really_in_the_draft(cid, monkeypatch):
    seen = {}

    def fake(step, prompt, **kw):
        seen.update(step=step, prompt=prompt, **kw)
        out = claims(("pea", SENT, "ANSYS is not in the material"), ("pea", SENT, "again"),
                     ("pea", "A sentence that is nowhere in the draft.", "x"), ("nope", SENT, "x"),
                     ("pea", "Then", "too short"), ("intro", 42, "not text"))
        out["claims"].append("junk")
        return out

    monkeypatch.setattr(llm, "call", fake)
    got = verify.audit(cid, 1, "MATERIAL TEXT", TEXTS)
    assert got == [{"section": "pea", "sentence": SENT, "reason": "ANSYS is not in the material"}]
    assert db.kv_get(cid, "claims:1") == got
    assert seen["step"] == "claim_audit" and seen["temperature"] == 0 and seen["system"] == verify.SYSTEM
    assert "MATERIAL TEXT" in seen["prompt"] and SENT in seen["prompt"] and "[intro]" in seen["prompt"]
    found = verify.audit_findings(cid, 1, TEXTS)
    assert [(x["section"], x["rule_id"]) for x in found] == [("pea", "D-CLAIM")]
    assert SENT in found[0]["message"] and "ANSYS is not in the material" in found[0]["message"]
    assert verify.audit_findings(cid, 1, {**TEXTS, "pea": "I rewrote it."}) == []  # the sentence is gone: no flag


def test_audit_offline_finds_nothing_and_a_failed_call_keeps_the_saved_result(cid, monkeypatch):
    assert verify.audit(cid, 1, "m", TEXTS) == [] and db.kv_get(cid, "claims:1") == []
    db.kv_set(cid, "claims:1", [{"section": "pea", "sentence": SENT, "reason": ""}])
    monkeypatch.setattr(llm, "call", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
    assert verify.audit(cid, 1, "m", TEXTS) == [{"section": "pea", "sentence": SENT, "reason": ""}]
    monkeypatch.setattr(llm, "call", lambda *a, **k: {"unexpected": 1})
    assert verify.audit(cid, 1, "m", TEXTS)[0]["sentence"] == SENT
    assert verify.audit(cid, 1, "m", {"pea": "  "}) == []  # nothing drafted: no call


# ---------- in the draft and the review flags ----------

def put(cid, sheet=SHEET):
    facts.save_facts(cid, 1, sheet)
    facts.attest(cid, 1, "Test Client One")


def test_draft_findings_and_review_flags_carry_every_check(cid, monkeypatch):
    put(cid, {**SHEET, "fields": {**SHEET["fields"], "duration": "Jan 2020 - Jun 2021, about 6 months"}})
    clean = draft.draft_ce(cid, 1)
    assert not [x for x in clean["findings"] if x["rule_id"].startswith(("D-CALC", "D-FIG", "D-CITE", "D-CLAIM"))]
    assert msgs(clean["findings"], "D-DUR")  # the offline draft is made from the sheet, so only the sheet is wrong

    def wrong(out):
        s = out["sections"]
        s["pea"] += "\n\nThe load was 12 + 8 = 21 kN, see Figure 7, as Brown (2021) found."
        s["creative"] = SENT
        s["org_chart"] = "[FIGURE 1: org chart. Source: made_up.pdf]"
        return out

    patch(monkeypatch, draft=wrong, claim_audit=lambda out: claims(("creative", SENT, "no ANSYS in the material")))
    r = draft.draft_ce(cid, 1, overwrite=True)
    assert "Source: the client's own file, to be chosen" in r["sections"]["org_chart"]
    assert "made_up" not in outline.load_text(cid, 1, "org_chart")
    for rule in ("D-CALC", "D-FIG", "D-CITE", "D-CLAIM", "D-DUR"):
        assert msgs(r["findings"], rule), rule
    flags = draft.review_flags(cid, 1)
    assert any(f["level"] == "critical" and SENT in f["reason"] for f in flags["creative"])
    reasons = " ".join(f["reason"] for f in flags["pea"])
    assert "does not work out" in reasons
    assert any(f["level"] == "critical" and "does not work out" in f["reason"] for f in flags["pea"])
    assert any("months apart" in f["reason"] for f in flags["intro"])
