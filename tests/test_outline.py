"""Outline + feedback in offline mock mode, with a throwaway DB and synthetic facts only."""
import copy

import pytest

from core import db, llm, outline, rules, templates

FACTS = {
    "project_id": "p1", "qa": [{"q": "What did you do first?", "a": "Measured the test piece."}],
    "fields": {"title": "Test Rig Alpha", "location": "Testville", "duration": "2 months", "role": "test engineer",
               "team": "solo", "team_size": 1, "organisation": "Fake University", "tools": ["ToolX"],
               "standards": [], "steps": ["measure the piece"], "results": [], "problems": []},
    "attested_by": "Fake Client", "attested_at": "2026-01-01",
}


@pytest.fixture
def case(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    return db.create_case("TS-0001")


def test_section_save_load_roundtrip(case):
    assert outline.load_text(case, 1, "intro") == ""
    outline.save_text(case, 1, "intro", "I did it.\n\nSecond paragraph.")
    assert outline.load_text(case, 1, "intro") == "I did it.\n\nSecond paragraph."
    assert outline.load_text(case, 2, "intro") == ""
    assert db.kv_get(case, "section:1:intro") == {"text": "I did it.\n\nSecond paragraph."}


def test_field_map_matches_template_sections():
    assert set(outline.SECTION_FIELDS) == {s["key"] for s in templates.SECTIONS}


def test_outline_without_facts_is_all_blanks(case):
    for s in templates.SECTIONS:
        out = outline.outline_for_section(case, 1, s["key"])
        assert "[MISSING:" in out, s["key"]
        assert "Test Rig Alpha" not in out


def test_outline_uses_only_given_facts(case):
    db.kv_set(case, "facts:1", FACTS)
    intro = outline.outline_for_section(case, 1, "intro")
    assert "Test Rig Alpha" in intro and "Testville" in intro and "Fake University" in intro
    assert "[MISSING:" not in intro
    codes = outline.outline_for_section(case, 1, "codes")
    assert "[MISSING: codes and standards]" in codes
    no_org = copy.deepcopy(FACTS)
    del no_org["fields"]["organisation"]
    db.kv_set(case, "facts:1", no_org)
    out = outline.outline_for_section(case, 1, "intro")
    assert "[MISSING: organisation or university]" in out and "Fake University" not in out


def test_outline_unknown_section(case):
    with pytest.raises(ValueError):
        outline.outline_for_section(case, 1, "nope")


def test_feedback_returns_short_suggestion_list(case):
    db.kv_set(case, "facts:1", FACTS)
    out = outline.feedback(case, 1, "intro", "We built something somewhere.")
    assert isinstance(out, list) and len(out) == 2
    assert all(isinstance(s, str) and 0 < len(s) < 400 for s in out)
    assert "project title" in out[1]  # the Fact Sheet title is not in the draft
    assert isinstance(outline.feedback(case, 3, "pea", "I tested it."), list)  # no facts at all


def test_prompts_carry_the_boundary(case, monkeypatch):
    db.kv_set(case, "facts:1", FACTS)
    monkeypatch.setattr(rules, "LLM_RULES", [("A", "pea", "RULE-MARKER-123"), ("B", None, "WHOLE-CE-RULE"),
                                             ("C", "summary", "OTHER-SECTION-RULE")])
    seen = {}

    def fake(step, prompt, **kw):
        seen[step] = (prompt, kw["system"])
        return "- a" if step == "outline" else ["s"]

    monkeypatch.setattr(llm, "call", fake)
    outline.outline_for_section(case, 1, "pea")
    outline.feedback(case, 1, "pea", "MY-DRAFT-TEXT")
    for step in ("outline", "feedback"):
        assert "Use only the facts provided" in seen[step][1]
        assert "[MISSING: what is needed]" in seen[step][1]
        assert "Test Rig Alpha" in seen[step][0]
    assert "Do NOT rewrite" in seen["feedback"][1]
    prompt = seen["feedback"][0]
    assert "RULE-MARKER-123" in prompt and "WHOLE-CE-RULE" in prompt and "MY-DRAFT-TEXT" in prompt
    assert "OTHER-SECTION-RULE" not in prompt
