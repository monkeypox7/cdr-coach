"""Tests for the deterministic CE rule checker. SYNTHETIC text only (fake client, fake project)."""
import math

import pytest

from core import rules, templates

pytestmark = pytest.mark.mech  # the Mech template numbers; the Guidelines numbers are in test_profile_guidelines.py

SENT = "I checked the fake pump model and then I tested the sample with care. "  # 14 words, 1st person, past
SENT_W = len(SENT.split())


def past(n):
    """First person past tense text with at least n words."""
    return (SENT * math.ceil(n / SENT_W)).strip()


def present(n):
    return ("The fake pump is a device that moves water and it has a motor. " * math.ceil(n / 14)).strip()


def third(n):
    return ("The project was completed and the pump was tested by the team. " * math.ceil(n / 12)).strip()


def blocks(*texts):
    return "\n\n".join(texts)


def ids(findings):
    return {f.rule_id for f in findings}


def one(findings, rule_id):
    return [f for f in findings if f.rule_id == rule_id]


# ---------- templates ----------

def test_sections_shape_and_order():
    assert [s["key"] for s in templates.SECTIONS] == [
        "intro", "background", "objectives", "nature_of_work", "org_chart", "duties", "pea",
        "problems", "creative", "team", "codes", "summary"]
    for s in templates.SECTIONS:
        assert set(s) == {"key", "label", "hint", "starters"}
        assert s["label"] and s["hint"] and isinstance(s["starters"], list)
        assert s["hint"].isascii() and all(x.isascii() for x in s["starters"])


def test_duties_starters_start_with_to_and_literature_starters():
    duties = next(s for s in templates.SECTIONS if s["key"] == "duties")
    assert duties["starters"] and all(x.startswith("To ") for x in duties["starters"])
    lit = templates.PEA_PARTS[0]
    assert "I learned about" in lit["starters"] and "I enhanced my knowledge regarding" in lit["starters"]


def test_pea_parts_and_section_rules():
    assert len(templates.PEA_PARTS) == 5
    assert all(p["label"] and p["starters"] for p in templates.PEA_PARTS)
    keys = {s["key"] for s in templates.SECTIONS}
    assert set(templates.SECTION_RULES) <= keys
    pea = templates.SECTION_RULES["pea"]
    assert (pea["min_words"], pea["person"], pea["tense"]) == (150, "first", "past")  # Mech template, above 150
    assert "min_paragraphs" not in pea and "min_para_words" not in pea  # the 5 x 150 rule is the general template
    prb = templates.SECTION_RULES["problems"]
    assert prb["about_words"] == (120, 180) and "min_paragraphs" not in prb
    assert (rules.WORDS_MIN, rules.WORDS_MAX) == (600, 800)
    assert rules.COUNTED == ("nature_of_work", "pea", "problems", "creative", "team", "codes")
    assert templates.SECTION_RULES["objectives"]["min_items"] == 3


# ---------- helpers ----------

def test_count_words_and_paragraphs():
    assert rules.count_words("") == 0
    assert rules.count_words("one two\nthree  four") == 4
    assert rules.paragraphs("a b\n\nc\r\n\r\n\n d") == ["a b", "c", "d"]
    assert rules.paragraphs("   ") == []


def test_figure_slots():
    t = "Text [FIGURE 1: block diagram] more\n\n[figure 2: result plot]"
    assert rules.figure_slots(t) == ["[FIGURE 1: block diagram]", "[figure 2: result plot]"]
    assert rules.figure_slots("no markers here, [FIGURE without number]") == []


# ---------- G2 numbering ----------

def test_number_paragraphs_continuous_in_template_order_skips_empty():
    secs = {"summary": "S1\n\nS2", "intro": "I1", "background": "  ", "pea": "P1\n\nP2\n\nP3"}
    got = rules.number_paragraphs(secs)
    assert got == [(1, "intro", "I1"), (2, "pea", "P1"), (3, "pea", "P2"), (4, "pea", "P3"),
                   (5, "summary", "S1"), (6, "summary", "S2")]


def test_number_paragraphs_empty_and_unknown_keys():
    assert rules.number_paragraphs({}) == []
    assert rules.number_paragraphs({"nonsense": "x"}) == []


# ---------- M1 unfilled blank, empty section, unknown section ----------

def test_m1_unfilled_blank_is_error():
    f = rules.check_section("intro", "The project ran for 3 months, solo. [MISSING: project location]")
    m = one(f, "M1")
    assert len(m) == 1 and m[0].severity == "error" and m[0].section == "intro"
    assert "unfilled blank" in m[0].message and "project location" in m[0].message


def test_m1_absent_when_text_complete():
    f = rules.check_section("intro", "I did this solo project for 3 months at the fake college.")
    assert "M1" not in ids(f)


def test_empty_section_is_g5_error():
    f = rules.check_section("pea", "   \n ")
    assert [(x.rule_id, x.severity, x.section) for x in f] == [("G5", "error", "pea")]


def test_unknown_section_key_warns():
    f = rules.check_section("bogus", "text")
    assert [(x.rule_id, x.severity) for x in f] == [("G5", "warn")]


# ---------- intro ----------

def test_intro_pass():
    f = rules.check_section("intro", "This episode covers a fake pump project done solo from March 2021 to June 2021.")
    assert not ids(f) & {"INT-TEAM", "INT-DURATION"}


def test_intro_fail():
    f = rules.check_section("intro", "This episode covers a fake pump project at the fake college.")
    assert {"INT-TEAM", "INT-DURATION"} <= ids(f)
    assert all(x.severity == "warn" for x in f)


def test_intro_duration_in_months():
    f = rules.check_section("intro", "A team project at the fake college lasting 6 months.")
    assert "INT-DURATION" not in ids(f) and "INT-TEAM" not in ids(f)


# ---------- background ----------

def test_background_pass():
    f = rules.check_section("background", blocks(present(70), past(40)))
    assert not ids(f) & {"BG-PARAS", "BG-LINES", "BG-TENSE"}


def test_background_paragraph_count_fail():
    assert "BG-PARAS" in ids(rules.check_section("background", present(70)))
    assert "BG-PARAS" in ids(rules.check_section("background", blocks(present(70), past(40), past(40))))


def test_background_p1_short_warns():
    f = rules.check_section("background", blocks("The fake pump is small.", past(40)))
    assert [x.severity for x in one(f, "BG-LINES")] == ["warn"]


def test_background_tense_fail():
    f = rules.check_section("background", blocks(past(70), present(40)))
    t = one(f, "BG-TENSE")
    assert t and all(x.severity == "warn" for x in t)


# ---------- objectives ----------

def test_objectives_pass():
    t = "The main objective was to test the fake pump.\n- To reduce cost\n- To improve flow"
    assert "OBJ-ITEMS" not in ids(rules.check_section("objectives", t))


def test_objectives_fail():
    f = rules.check_section("objectives", "The main objective was to test the fake pump.\n- To reduce cost")
    o = one(f, "OBJ-ITEMS")
    assert len(o) == 1 and o[0].severity == "error" and "2" in o[0].message


# ---------- nature of work ----------

def test_nature_pass():
    f = rules.check_section("nature_of_work", past(100))
    assert not ids(f) & {"NOW-WORDS", "NOW-PERSON", "NOW-TENSE"}


def test_nature_length_fail_warns_with_number():
    short = one(rules.check_section("nature_of_work", past(20)), "NOW-WORDS")
    long = one(rules.check_section("nature_of_work", past(400)), "NOW-WORDS")
    assert short and short[0].severity == "warn" and "28" in short[0].message
    assert long and long[0].severity == "warn"


def test_nature_person_and_tense_fail():
    f = rules.check_section("nature_of_work", present(100))
    assert {"NOW-PERSON", "NOW-TENSE"} <= ids(f)
    assert all(x.severity == "warn" for x in f if x.rule_id in ("NOW-PERSON", "NOW-TENSE"))


def test_we_instead_of_i_warns():
    t = "We checked the fake pump and then we tested the sample with care. I checked it too. " * 8
    f = one(rules.check_section("nature_of_work", t), "NOW-PERSON")
    assert f and "we" in f[0].message.lower()


# ---------- duties ----------

DUTIES6 = "\n".join(f"To do step {i} of the fake project" for i in range(6))


def test_duties_pass():
    assert not ids(rules.check_section("duties", DUTIES6)) & {"DUT-ITEMS", "DUT-TO"}


def test_duties_too_few_is_error():
    f = one(rules.check_section("duties", "\n".join(DUTIES6.split("\n")[:4])), "DUT-ITEMS")
    assert f and f[0].severity == "error" and "4" in f[0].message


def test_duties_too_many_warns():
    f = one(rules.check_section("duties", DUTIES6 + "\nTo do step 7\nTo do step 8"), "DUT-ITEMS")
    assert f and f[0].severity == "warn"


def test_duties_must_start_with_to():
    bad = DUTIES6.replace("To do step 2", "Did step 2")
    f = one(rules.check_section("duties", bad), "DUT-TO")
    assert len(f) == 1 and f[0].severity == "error" and "step 2" in f[0].message


def test_duties_accept_bullets_and_numbers():
    t = "\n".join(f"{i + 1}. To do step {i}" for i in range(3)) + "\n- To do step 4\n* To do step 5"
    assert not ids(rules.check_section("duties", t)) & {"DUT-ITEMS", "DUT-TO"}


# ---------- PEA ----------

PEA_OK = blocks(
    "Literature review. " + past(28),
    "Parameters. " + past(28),
    "Design. " + past(28),
    "Simulation. " + past(28),
    "Results. " + past(28),
    past(14))  # about 160 words


def test_pea_pass():
    f = rules.check_section("pea", PEA_OK)
    assert not ids(f) & {"PEA-MINW", "PEA-PARAS", "PEA-PERSON", "PEA-TENSE"}


def test_pea_minimum_is_150_words_in_total_not_per_paragraph():
    def words(n):
        return " ".join(["word"] * n)
    assert "PEA-MINW" not in ids(rules.check_section("pea", words(150)))
    f = one(rules.check_section("pea", words(149)), "PEA-MINW")
    assert f and f[0].severity == "error" and "149" in f[0].message and "150" in f[0].message
    assert "PEA-PARAS" not in ids(rules.check_section("pea", past(150)))  # one paragraph is fine in the Mech template


def test_pea_figure_slots_and_blanks_are_not_words():
    t = "word " * 140 + "[FIGURE 1: " + "alt " * 30 + "] [MISSING: " + "need " * 20 + "]"
    assert one(rules.check_section("pea", t), "PEA-MINW")


def test_pea_person_and_tense_warn_only():
    t = blocks(*[present(160)] * 5)
    f = rules.check_section("pea", t)
    assert {"PEA-PERSON", "PEA-TENSE"} <= ids(f)
    assert all(x.severity == "warn" for x in f if x.rule_id in ("PEA-PERSON", "PEA-TENSE"))


def test_pea_parts_all_present_passes():
    t = blocks(
        "I learned about fake pumps from research papers. " + past(140),
        "I selected the parameters and assumed the size. " + past(130),
        "I designed the model and checked the calculation. " + past(130),
        "I ran the simulation and the test. " + past(130),
        "I observed the result and wrote the conclusion. " + past(130))
    assert "PEA-PARTS" not in ids(rules.check_section("pea", t))


def test_pea_parts_missing_warns():
    t = blocks(*[("I wrote a note. " * 40).strip()] * 5)
    f = one(rules.check_section("pea", t), "PEA-PARTS")
    assert f and f[0].severity == "warn"
    assert "Literature review" in f[0].message and "Simulation or testing" in f[0].message


# ---------- technical problems ----------

def test_problems_pass():
    f = rules.check_section("problems", blocks(past(70), past(70)))  # two paragraphs, about 140 words
    assert not ids(f) & {"PRB-PARAS", "PRB-WORDS", "PRB-PERSON", "PRB-TENSE"}


def test_one_documented_problem_is_allowed():
    f = one(rules.check_section("problems", past(200)), "PRB-PARAS")
    assert not f


def test_problems_are_about_150_words_in_total():
    def two(n):
        return blocks(*(" ".join(["word"] * k) for k in (n // 2, n - n // 2)))
    for n in (120, 150, 180):
        assert "PRB-WORDS" not in ids(rules.check_section("problems", two(n)))
    for n in (119, 181):
        f = one(rules.check_section("problems", two(n)), "PRB-WORDS")
        assert f and f[0].severity == "warn" and str(n) in f[0].message


# ---------- creative, team, codes ----------

@pytest.mark.parametrize("key,rid", [("creative", "CRE-WORDS"), ("team", "TEAM-WORDS")])
def test_about_100_words_sections(key, rid):
    assert rid not in ids(rules.check_section(key, past(100)))
    f = one(rules.check_section(key, past(15)), rid)
    assert f and f[0].severity == "warn"


CODES2 = "I followed IS 456:2000 for the concrete mix and ISO 9001 for the quality records. " + past(60)


def test_codes_pass():
    assert not ids(rules.check_section("codes", CODES2)) & {"COD-CODES", "COD-WORDS"}


def test_codes_one_applicable_standard_is_enough():
    t = "I followed IS 456:2000 and later IS 456 again for the mix. " + past(60)
    f = one(rules.check_section("codes", t), "COD-CODES")
    assert not f


def test_codes_inapplicable_can_be_omitted():
    assert not rules.check_section("codes", "")


def test_codes_other_prefixes():
    t = "I used BS 8110 and AS/NZS 3000 and ASTM C150. " + past(60)
    assert "COD-CODES" not in ids(rules.check_section("codes", t))


# ---------- summary ----------

SUM_OK = blocks(third(70), "Through this project I improved my teamwork. I also gained better knowledge of pumps.")


def test_summary_pass():
    f = rules.check_section("summary", SUM_OK)
    assert not ids(f) & {"SUM-PARAS", "SUM-LINES", "SUM-PERSON", "SUM-TENSE", "SUM-SENT"}


def test_summary_paragraph_count_fail():
    assert one(rules.check_section("summary", third(70)), "SUM-PARAS")


def test_summary_p1_short_warns():
    f = rules.check_section("summary", blocks("The project was done.", "I improved my skills. I learned a lot."))
    assert one(f, "SUM-LINES")[0].severity == "warn"


def test_summary_p1_first_person_warns():
    f = rules.check_section("summary", blocks(past(70), "I improved my skills. I learned a lot."))
    p = one(f, "SUM-PERSON")
    assert p and p[0].severity == "warn" and "Paragraph 1" in p[0].message


def test_summary_p2_third_person_and_one_sentence_warn():
    f = rules.check_section("summary", blocks(third(70), "The skills were improved."))
    assert one(f, "SUM-PERSON") and one(f, "SUM-SENT")


def test_summary_tense_warn():
    f = rules.check_section("summary", blocks(present(70), "I improved my skills. I learned a lot."))
    assert one(f, "SUM-TENSE")


# ---------- org chart: only M1 applies ----------

def test_org_chart_only_figure_slot_is_clean():
    assert rules.check_section("org_chart", "[FIGURE 1: org chart from my own file]") == []


# ---------- whole CE: G3 total words, G5 missing, G6, G7 ----------

def full_ce():
    return {
        "intro": "This is a fake solo pump project from March 2021 to June 2021 at the fake college.",
        "background": blocks(present(70), past(40)),
        "objectives": "The main objective was to test the pump.\n- To cut cost\n- To raise flow",
        "nature_of_work": past(100),
        "org_chart": "[FIGURE 1: org chart]",
        "duties": DUTIES6,
        "pea": PEA_OK,
        "problems": blocks(past(70), past(70)),
        "creative": past(100),
        "team": past(100),
        "codes": CODES2,
        "summary": SUM_OK,
    }


def total_words(sections):
    """The G3 total: only the six sections that carry a word count in the Mech template."""
    return sum(rules.prose_words(sections[k]) for k in rules.COUNTED)


def test_g3_pass_inside_range():
    ce = full_ce()
    n = total_words(ce)
    assert 600 <= n <= 800, n
    assert "G3" not in ids(rules.check_ce(ce))


def test_g3_below_range_warns_with_number():
    ce = full_ce()
    ce["pea"] = past(14)
    n = total_words(ce)
    assert n < 600
    g = one(rules.check_ce(ce), "G3")
    assert len(g) == 1 and g[0].severity == "warn" and g[0].section is None and str(n) in g[0].message


def test_g3_above_range_warns():
    ce = full_ce()
    ce["pea"] = blocks(*[past(100)] * 3)
    n = total_words(ce)
    assert n > 800
    g = one(rules.check_ce(ce), "G3")
    assert g and str(n) in g[0].message


def test_g3_counts_only_the_six_template_sections():
    ce = full_ce()
    ce["background"] = blocks(present(1500), past(40))  # not in the Mech word count
    ce["summary"] = blocks(third(900), "I improved my teamwork. I gained better knowledge of pumps.")
    assert "G3" not in ids(rules.check_ce(ce))


def test_g5_missing_sections_error():
    ce = full_ce()
    del ce["intro"], ce["summary"], ce["codes"], ce["team"]
    f = [x for x in rules.check_ce(ce) if x.rule_id == "G5"]
    assert {x.section for x in f} == {"intro", "summary"} and all(x.severity == "error" for x in f)


def test_g5_unknown_section_warns():
    ce = full_ce()
    ce["extra"] = "text"
    f = [x for x in rules.check_ce(ce) if x.rule_id == "G5"]
    assert [(x.section, x.severity) for x in f] == [("extra", "warn")]


def test_check_ce_includes_section_findings():
    ce = full_ce()
    ce["objectives"] = "Only one line."
    assert "OBJ-ITEMS" in ids(rules.check_ce(ce))


SOFT_BAD = [
    "I simulated the part in ANSYS 2021 R1 with fine mesh.",
    "I designed the part in SolidWorks 2020 and exported it.",
    "I ran the model in the tool v19.2 on my laptop.",
    "I wrote the script in MATLAB R2021a for the plot.",
    "I used Python 3.9 for the data.",
    "I drew the plan in AutoCAD-2019 first.",
    "I used STAAD Pro version 20.07 for the frame.",
]
SOFT_OK = [
    "I simulated the part in ANSYS with fine mesh.",
    "I designed the part in SolidWorks and exported it.",
    "The velocity v1 was 5 m/s and v2 was 7 m/s.",
    "I checked the mix against IS 456:2000 and BS 8110.",
    "In March 2021 I started the work with 2000 N force.",
]


@pytest.mark.parametrize("sentence", SOFT_BAD)
def test_g6_software_version_flagged(sentence):
    ce = full_ce()
    ce["pea"] = PEA_OK + "\n\n" + sentence
    g = one(rules.check_ce(ce), "G6")
    assert len(g) == 1 and g[0].section == "pea" and g[0].severity == "error"


@pytest.mark.parametrize("sentence", SOFT_OK)
def test_g6_clean_text_not_flagged(sentence):
    ce = full_ce()
    ce["pea"] = PEA_OK + "\n\n" + sentence
    assert "G6" not in ids(rules.check_ce(ce))


def test_g6_only_design_sections():
    ce = full_ce()
    ce["intro"] = "A fake solo project of 3 months using ANSYS 2021 R1."
    assert "G6" not in ids(rules.check_ce(ce))
    ce["problems"] = blocks(past(140) + " I used SolidWorks 2020.", past(140))
    assert one(rules.check_ce(ce), "G6")[0].section == "problems"


G7_BAD = [
    "[FIGURE 2: Stress plot 12/03/2021]",
    "[FIGURE 2: Stress plot taken on 12 March 2021]",
    "[FIGURE 2: Mesh, March 2021]",
    "[FIGURE 2: Plot saved 2021-03-12]",
    "Figure 3: Mesh generated on March 2021",
    "Fig. 4 - Result on 3.5.2021",
]
G7_OK = [
    "[FIGURE 2: Stress plot of the fake part]",
    "Figure 3: Mesh of the fake part",
    "[FIGURE 2: Load of 2000 N on the fake part]",
    "In March 2021 I started the work.",
]


@pytest.mark.parametrize("note", G7_BAD)
def test_g7_dates_in_figure_notes_flagged(note):
    ce = full_ce()
    ce["pea"] = PEA_OK + "\n\n" + note
    g = one(rules.check_ce(ce), "G7")
    assert len(g) == 1 and g[0].section == "pea" and g[0].severity == "error"


@pytest.mark.parametrize("note", G7_OK)
def test_g7_clean_notes_not_flagged(note):
    ce = full_ce()
    ce["pea"] = PEA_OK + "\n\n" + note
    assert "G7" not in ids(rules.check_ce(ce))


# ---------- case level: G1, G5 across CEs, G9 ----------

def test_g1_three_ces_pass_and_fail():
    ce = full_ce()
    assert "G1" not in ids(rules.check_case([ce, ce, ce], True))
    g = one(rules.check_case([ce, ce], True), "G1")
    assert len(g) == 1 and g[0].severity == "error" and "2" in g[0].message
    assert one(rules.check_case([], True), "G1")


def test_g9_work_letter():
    ce = full_ce()
    assert "G9" not in ids(rules.check_case([ce, ce, ce], True))
    g = one(rules.check_case([ce, ce, ce], False), "G9")
    assert len(g) == 1 and g[0].severity == "warn" and g[0].section is None


def test_g5_same_format_across_ces():
    a, b, c = full_ce(), full_ce(), full_ce()
    assert "G5" not in ids(rules.check_case([a, b, c], True))
    del b["team"]
    g = one(rules.check_case([a, b, c], True), "G5")
    assert len(g) == 1 and g[0].section == "team" and "CE 2" in g[0].message


# ---------- LLM rules ----------

def test_llm_rules_shape():
    assert rules.LLM_RULES
    keys = {s["key"] for s in templates.SECTIONS}
    seen = set()
    for rid, key, desc in rules.LLM_RULES:
        assert rid not in seen and desc and desc.isascii()
        assert key is None or key in keys
        seen.add(rid)
    assert "G4" in seen


def test_a_sentence_that_starts_with_My_is_first_person():
    text = "My role was to check the fake pump model. " + past(60)
    assert not [f for f in rules.check_section("nature_of_work", text) if f.rule_id == "NOW-PERSON"]


def test_a_paragraph_that_is_only_a_blank_is_not_also_a_person_or_tense_error():
    text = past(60) + "\n\n[MISSING: technical problem 2 with its cause and fix]"
    found = [f for f in rules.check_section("problems", text) if f.rule_id.rsplit("-", 1)[-1] in ("PERSON", "TENSE")]
    assert not found
    assert [f for f in rules.check_section("problems", text) if f.rule_id == "M1"]  # the blank itself is still reported
