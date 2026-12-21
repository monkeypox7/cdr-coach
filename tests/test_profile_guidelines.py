"""Guidelines rule profile (Career Episode Guidelines.docx) and its switch to the Mech profile.
SYNTHETIC text only (fake client, fake project). The conftest starts every test on Mech; these switch to Guidelines."""
import math

import pytest

from core import completion, db, draft, facts, outline, projects, rules, templates

SENT = "I checked the fake pump model and then I tested the sample with care. "  # 14 words, 1st person, past
KEYS = [s["key"] for s in templates.SECTIONS]


def past(n):
    return (SENT * math.ceil(n / len(SENT.split()))).strip()


def blocks(*texts):
    return "\n\n".join(texts)


def ids(findings):
    return {f.rule_id for f in findings}


@pytest.fixture(autouse=True)
def guide():
    templates.use("guidelines")


# ---------- the switch ----------

def test_guidelines_is_the_default_and_mech_is_the_option():
    assert templates.DEFAULT_PROFILE == "guidelines" and templates.PROFILE["name"] == "guidelines"
    assert (rules.WORDS_MIN, rules.WORDS_MAX) == (2000, 2500) and "org_chart" not in rules.COUNTED
    assert templates.SECTION_RULES["pea"]["min_words"] == 750 and templates.SECTION_RULES["pea"]["min_paragraphs"] == 5
    assert templates.OPTIONAL == set()
    templates.use("mech")
    assert (rules.WORDS_MIN, rules.WORDS_MAX) == (600, 800) and templates.SECTION_RULES["pea"]["min_words"] == 150
    assert templates.OPTIONAL == {"problems", "creative", "team", "codes"}


def test_unknown_profile_is_refused_and_hints_follow_the_profile():
    with pytest.raises(ValueError):
        templates.use("bogus")
    hint = {s["key"]: s["hint"] for s in templates.SECTIONS}
    assert "750" in hint["pea"] and "At least 2 technical problems" in hint["problems"]
    templates.use("mech")
    assert "750" not in {s["key"]: s["hint"] for s in templates.SECTIONS}["pea"]


# ---------- sections ----------

def test_duties_may_start_with_to_or_a_past_tense_verb_but_one_style():
    verbs = "\n".join(["Conducted a literature review of tensile testing.", "Selected the materials and software.",
                       "Performed the design and calculations.", "Developed the simulation model.",
                       "Evaluated the simulation outputs.", "Identified technical problems and fixed them."])
    assert not ids(rules.check_section("duties", verbs)) & {"DUT-TO", "DUT-STYLE", "DUT-ITEMS"}
    to = "\n".join(f"To do step {i} of the fake work" for i in range(6))
    assert not ids(rules.check_section("duties", to)) & {"DUT-TO", "DUT-STYLE"}
    mixed = to.replace("To do step 0", "Did step 0")
    assert "DUT-STYLE" in ids(rules.check_section("duties", mixed)) and "DUT-TO" not in ids(rules.check_section("duties", mixed))
    bad = to.replace("To do step 0", "Step 0 of the fake work")
    assert "DUT-TO" in ids(rules.check_section("duties", bad))


def test_duties_are_one_line_each():
    long = "\n".join(["To " + "do the fake work " * 12] + [f"To do step {i}" for i in range(5)])
    assert "DUT-LINE" in ids(rules.check_section("duties", long))
    assert "DUT-LINE" not in ids(rules.check_section("duties", "\n".join(f"To do step {i}" for i in range(6))))


def test_pea_needs_750_words_in_5_paragraphs():
    good = blocks(*[past(160)] * 5)
    assert not ids(rules.check_section("pea", good)) & {"PEA-MINW", "PEA-PARAS"}
    assert "PEA-PARAS" in ids(rules.check_section("pea", blocks(*[past(200)] * 4)))
    assert "PEA-MINW" in ids(rules.check_section("pea", blocks(*[past(100)] * 5)))


def test_two_problems_of_about_130_words_each():
    good = blocks(past(130), past(130))
    assert not ids(rules.check_section("problems", good)) & {"PRB-PARAS", "PRB-WORDS"}
    assert "PRB-PARAS" in ids(rules.check_section("problems", past(130)))
    assert "PRB-WORDS" in ids(rules.check_section("problems", blocks(past(40), past(40))))


def test_creative_works_3_lines_about_40_to_70_words():
    assert not ids(rules.check_section("creative", past(45))) & {"CRE-WORDS", "CRE-LINES"}
    assert {"CRE-WORDS", "CRE-LINES"} <= ids(rules.check_section("creative", past(20)))
    assert "CRE-WORDS" in ids(rules.check_section("creative", past(130)))


def test_codes_need_two_standards():
    two = "I followed IS 456:2000 for the mix and ISO 9001 for the records. " + past(40)
    one = "I followed IS 456:2000 for the mix. " + past(40)
    assert "COD-CODES" not in ids(rules.check_section("codes", two))
    assert "COD-CODES" in ids(rules.check_section("codes", one))


def test_background_paragraph_2_is_third_person_past_passive():
    p1 = "The fake pump is a device that moves water. " * 6
    active = "I reviewed the papers and I designed the model."
    passive = "The papers were reviewed and the model was designed by the applicant."
    assert "BG-PASSIVE" in ids(rules.check_section("background", blocks(p1, active)))
    assert "BG-PASSIVE" not in ids(rules.check_section("background", blocks(p1, passive)))
    assert "BG-TENSE" not in ids(rules.check_section("background", blocks(p1, passive)))  # present tense is only acceptable


def test_g3_counts_every_section_except_the_org_chart():
    sec = {k: "word " * 50 for k in KEYS}
    n = 11 * 50
    f = [x for x in rules.check_ce(sec) if x.rule_id == "G3"]
    assert f and f[0].severity == "warn" and f"{n:,}" in f[0].message and "Guidelines" in f[0].message
    sec["pea"] = "word " * (2200 - 10 * 50)
    assert not [x for x in rules.check_ce(sec) if x.rule_id == "G3"]
    sec["org_chart"] = "word " * 900  # not counted
    assert not [x for x in rules.check_ce(sec) if x.rule_id == "G3"]


# ---------- consistency across sections ----------

PEA = blocks("I reviewed papers about tensile testing and fatigue of steel specimens.",
             "I selected stainless steel and carbon steel materials and chose the UTM machine.",
             "I designed the dog bone specimen in SolidWorks using extrude and fillet commands.",
             "I simulated the tensile load in ANSYS with fine tetrahedral meshing and fixed support.",
             "I compared the stress results of the simulation with the experiment values and concluded.")
DUTIES = ["To review papers about tensile testing", "To select the steel materials and the UTM machine",
          "To design the dog bone specimen in SolidWorks", "To simulate the tensile load in ANSYS",
          "To compare the stress results"]


def cons(**over):
    sec = {"pea": PEA, "duties": "\n".join(DUTIES), "problems": "I fixed the slip with a tapered grip and a mesh error with a fillet.",
           "creative": "I added a tapered grip with a fillet.", "summary": "The tensile test was completed."}
    sec.update(over)
    return ids(rules.check_ce(sec))


def test_consistent_sections_raise_nothing():
    assert not cons() & {"DUT-PEA", "DUT-ORDER", "CRE-LINK", "SUM-CONS"}


def test_a_duty_the_pea_never_explains_is_flagged():
    assert "DUT-PEA" in cons(duties="\n".join(DUTIES + ["To weld the frame of the conveyor"]))


def test_duties_out_of_pea_order_are_flagged():
    assert "DUT-ORDER" in cons(duties="\n".join(reversed(DUTIES)))


def test_creative_works_must_come_from_a_solution():
    assert "CRE-LINK" in cons(creative="I invented a hydraulic clamp mechanism with spring loaded jaws and sensors.")


def test_summary_numbers_must_be_in_the_pea_or_problems():
    assert "SUM-CONS" in cons(summary="The specimen reached 450 MPa before it failed.")
    assert "SUM-CONS" not in cons(summary="The specimen reached 450 MPa.", pea=PEA + "\n\nThe stress was 450 MPa.")


def test_mech_profile_does_not_run_the_consistency_checks():
    templates.use("mech")
    assert not cons(duties="To weld the frame of the conveyor") & {"DUT-PEA", "DUT-ORDER", "CRE-LINK", "SUM-CONS"}


# ---------- draft: required sections stay visible blanks, nothing invented ----------

FL = {"problems": [], "standards": [], "team": "solo"}


def test_empty_required_sections_become_blanks_the_applicant_can_answer():
    d = draft._ask_minimums
    assert d("problems", "", FL) == ("[MISSING: technical problem 1 with its cause and fix]\n\n"
                                      "[MISSING: technical problem 2 with its cause and fix]")
    assert d("creative", "", FL) == "[MISSING: your own creative or original idea in this project]"
    assert d("team", "", FL) == "[MISSING: how you planned your tasks and reported progress]"
    assert d("team", "", {**FL, "team": "team"}) == "[MISSING: how tasks were shared in the team]"
    assert d("codes", "", FL).count("[MISSING") == 2


def test_one_problem_or_one_standard_asks_for_the_second_only():
    one = "I found a mesh error that stopped the run."
    assert d_ask("problems", one).endswith("[MISSING: technical problem 2 with its cause and fix]")
    assert d_ask("problems", one, problems=["Problem: a | Cause: b | Fix: c"] * 2) == one  # facts hold two already
    assert d_ask("codes", "I followed IS 1608 for the test.").endswith("[MISSING: 1 more code or standard you followed]")
    two = "I followed IS 1608 and ISO 6892 for the test."
    assert d_ask("codes", two) == two
    assert d_ask("summary", "The project was completed.").endswith(
        "[MISSING: what you personally gained or learned from this project]")
    assert d_ask("summary", "Paragraph one.\n\nParagraph two.") == "Paragraph one.\n\nParagraph two."


def d_ask(key, text, **fl):
    return draft._ask_minimums(key, text, {**FL, **fl})


def test_second_item_blanks_can_be_omitted_but_the_first_cannot():
    legacy = completion.OPTIONAL_LEGACY.fullmatch
    for q in ("technical problem 2 with its cause and fix", "1 more code or standard you followed",
              "how you planned your tasks and reported progress",
              "what you personally gained or learned from this project"):
        assert legacy(q), q
    assert not legacy("technical problem 1 with its cause and fix")
    assert not legacy("your own creative or original idea in this project")


def test_mech_profile_adds_no_blanks():
    templates.use("mech")
    assert draft._ask_minimums("problems", "", FL) == ""


def test_model_instructions_follow_the_profile():
    g = draft._system()
    assert "Career Episode Guidelines" in g and "never team leadership" in g and "needs no team-management" not in g
    assert draft.SYSTEM in g and g.isascii()
    templates.use("mech")
    m = draft._system()
    assert "needs no team-management section" in m and "Never force a second problem" in m and m.isascii()


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()
    c = db.create_case("TS-0001")
    ids_ = [projects.add_manual_candidate(c, f"Fake project {i}", "told by client", "client said so",
                                          "academic")["id"] for i in (1, 2, 3)]
    projects.assign(c, {1: ids_[0], 2: ids_[1], 3: ids_[2]})
    return c


SHEET = {"fields": {
    "title": "Tensile test of a specimen", "location": "Sample Institute, City", "duration": "Jan 2020 - Jun 2020",
    "role": "Student designer", "team": "solo", "organisation": "Sample Institute of Technology",
    "tools": ["CAD software"], "steps": ["Designed the specimen", "Ran the analysis"], "results": ["Stress below yield"],
    "problems": ["Problem: mesh failed | Cause: sharp edge | Fix: added fillet"], "standards": ["IS 1608"],
    "people": ["Dr Fake Person - Project Supervisor", "Test Client One - Student designer (me)"]}}


def test_offline_draft_follows_the_guidelines(cid):
    facts.save_facts(cid, 1, SHEET)
    facts.attest(cid, 1, "Test Client One")
    s = draft.draft_ce(cid, 1)["sections"]
    assert "My position in the project was Student designer." in s["intro"]
    assert "Dr Fake Person - Project Supervisor" in s["org_chart"] and "[FIGURE 1:" in s["org_chart"]
    assert s["team"] == "[MISSING: how you planned your tasks and reported progress]"  # solo: not "no team to manage"
    assert s["team"] != draft._SOLO
    assert s["problems"].endswith("[MISSING: technical problem 2 with its cause and fix]")
    assert s["codes"].endswith("[MISSING: 1 more code or standard you followed]")
    assert s["creative"] == "[MISSING: your own creative or original idea in this project]"
    assert "Dr Fake Person" not in s["intro"] and "[MISSING: the draft of" not in "".join(s.values())


def test_blank_project_gives_only_blanks_in_every_required_section(cid):
    facts.save_facts(cid, 1, {"fields": {"title": ""}})
    facts.attest(cid, 1, "Test Client One")
    s = draft.draft_ce(cid, 1)["sections"]
    for k in ("problems", "creative", "team", "codes"):
        assert s[k].startswith("[MISSING"), k
    flags = draft.review_flags(cid, 1)
    assert all(k in flags for k in ("problems", "creative", "team", "codes"))


def test_a_duty_that_the_pea_lacks_shows_as_a_low_flag_in_the_review(cid):
    facts.save_facts(cid, 1, SHEET)
    facts.attest(cid, 1, "Test Client One")
    outline.save_text(cid, 1, "pea", PEA)
    outline.save_text(cid, 1, "duties", "\n".join(DUTIES + ["To weld the frame of the conveyor"]))
    reasons = draft.review_flags(cid, 1)["duties"]
    assert any(r["level"] == "low" and "Duties not found in the PEA" in r["reason"] for r in reasons)
    templates.use("mech")
    assert not any("Duties not found" in r["reason"] for r in draft.review_flags(cid, 1).get("duties", []))


def test_a_pea_short_only_because_facts_are_few_gets_no_length_flag(cid):
    facts.save_facts(cid, 1, SHEET)
    facts.attest(cid, 1, "Test Client One")
    short = ("I used CAD software. I Designed the specimen, then Ran the analysis and followed IS 1608.\n\n"
             "I saw that Stress below yield.")
    outline.save_text(cid, 1, "pea", short)
    assert draft._facts_used("pea", short, SHEET["fields"])
    reasons = " ".join(f["reason"].lower() for f in draft.review_flags(cid, 1).get("pea", []))
    assert "at least 750" not in reasons  # short, but every fact is in it: padding is not the fix
    outline.save_text(cid, 1, "pea", "I used CAD software.")  # facts left out: the length flag stays, as low
    low = [f for f in draft.review_flags(cid, 1)["pea"] if "at least 750" in f["reason"]]
    assert low and low[0]["level"] == "low"


# ---------- any shape of project comes out complete under the Guidelines ----------

TEAM_WORK = {"fields": {**SHEET["fields"], "team": "team", "team_size": "4", "team_tasks": "I wrote the test plan; two "
             "others built the rig.", "standards": ["IS 1608", "ISO 6892-1"], "creative_idea": "a tapered grip",
             "learning": "I learned to plan test runs", "problems": ["Problem: slip | Cause: smooth jaws | Fix: serrated jaws",
                                                                      "Problem: noise | Cause: loose cable | Fix: clamped it"]}}
SHAPES = {"solo academic with few facts": SHEET, "team work with rich facts": TEAM_WORK,
          "only a title": {"fields": {"title": "Fake project"}}, "nothing at all": {"fields": {"title": ""}}}


@pytest.mark.parametrize("shape", SHAPES)
def test_every_shape_gives_all_twelve_sections_visible_blanks_and_a_review_word_file(cid, shape):
    from docx import Document

    from core import export
    facts.save_facts(cid, 1, SHAPES[shape])
    facts.attest(cid, 1, "Test Client One")
    s = draft.draft_ce(cid, 1)["sections"]
    assert list(s) == KEYS and all(t.strip() for t in s.values()), [k for k, t in s.items() if not t.strip()]
    assert "[MISSING: the draft of" not in "".join(s.values())  # a model that returns nothing is a different blank
    flags = draft.review_flags(cid, 1)
    assert all(k in flags for k, t in s.items() if "[MISSING" in t)  # every blank is listed for the applicant
    paras = Document(str(export.export_ce(cid, 1))).paragraphs
    assert sum(p.text.startswith("REVIEW REQUIRED: ") for p in paras) == len(flags)
    if any("[MISSING" in t for t in s.values()):
        assert export.clean_blockers(cid, 1)  # the clean copy waits until every blank is answered and ticked
    if shape == "team work with rich facts":  # facts for two problems and two standards: no blank asked for them
        assert "[MISSING: technical problem" not in s["problems"] and "1 more code" not in s["codes"]
        assert "[MISSING: how you planned" not in s["team"] and "Dr Fake Person" in s["org_chart"]
