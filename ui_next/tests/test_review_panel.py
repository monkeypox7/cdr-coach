"""Applicant review on the client page: tick each section, then the clean Word file unlocks. Synthetic client only, offline,
throw-away data folder. Run on its own: .venv\\Scripts\\python.exe -m pytest ui_next -q"""
import io
import sys
from pathlib import Path

import pytest
from docx import Document
from streamlit.testing.v1 import AppTest

UI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(UI))
import data  # noqa: E402
from core import db, draft, facts, projects, templates  # noqa: E402

KEYS = [s["key"] for s in templates.SECTIONS]


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    monkeypatch.delenv("CE_DATA", raising=False)
    monkeypatch.setattr(data, "JOBS", {})
    monkeypatch.setattr(data, "_OVERVIEW", {})
    db.init_db()
    c = db.create_case("PS-0011")
    p = projects.add_manual_candidate(c, "Test project", "Documented project", "Applicant report", "academic")
    projects.assign(c, {1: p["id"]})
    facts.attest(c, 1, "Applicant One")
    for k in KEYS:
        db.kv_set(c, f"section:1:{k}", {"text": f"First paragraph of {k}.\n\nSecond paragraph of {k}."})
    return c


def opened(c):
    at = AppTest.from_file(str(UI / "app.py"), default_timeout=60).run()
    at.session_state["view"], at.session_state["open"] = "Client reports", c
    return at.run()


def box(at, c, key):
    return at.checkbox(key=f"rv_{c}_1_{key}")


def name(at, c, who="Applicant One"):
    at.text_input(key=f"rvby_{c}_1").set_value(who).run()


def clean_button(at):
    return [b for b in at.get("download_button") if b.label == "Download clean CE 1 (.docx)"]


def test_the_panel_lists_every_section_and_nothing_is_tickable_without_a_name(cid):
    at = opened(cid)
    assert not at.exception
    assert [box(at, cid, k).label for k in KEYS] == [s["label"] for s in templates.SECTIONS]
    assert all(box(at, cid, k).disabled and not box(at, cid, k).value for k in KEYS)
    assert not clean_button(at) and "0 of 12 sections ticked" in " ".join(m.value for m in at.markdown)


def test_ticking_saves_with_the_name_and_the_clean_file_unlocks_only_when_all_are_ticked(cid):
    at = opened(cid)
    name(at, cid)
    assert not box(at, cid, "intro").disabled
    for i, k in enumerate(KEYS, 1):
        box(at, cid, k).check().run()
        assert draft.sections_reviewed(cid, 1)[k]["by"] == "Applicant One"
        assert bool(clean_button(at)) == (i == len(KEYS)), f"the clean download shows only after the last tick ({i})"
    assert not at.exception and "sections ticked" not in " ".join(m.value for m in at.markdown)
    got = Document(io.BytesIO(data.clean_docx_bytes(cid, 1)))
    assert got.paragraphs[0].text == "Career Episode 1"
    assert not any("Read and confirmed" in p.text for p in got.paragraphs)
    assert not any(p.text.startswith("REVIEW REQUIRED") for p in got.paragraphs)


def test_taking_a_tick_back_locks_the_clean_file_again_and_a_name_is_not_needed_for_that(cid):
    for k in KEYS:
        draft.mark_reviewed(cid, 1, k, "Applicant One")
    at = opened(cid)
    assert clean_button(at) and at.text_input(key=f"rvby_{cid}_1").value == "Applicant One"  # the last name is remembered
    at.text_input(key=f"rvby_{cid}_1").set_value("").run()
    assert not box(at, cid, "pea").disabled  # a ticked box can always be taken back
    box(at, cid, "pea").uncheck().run()
    assert "pea" not in draft.sections_reviewed(cid, 1) and not clean_button(at)
    assert "11 of 12 sections ticked" in " ".join(m.value for m in at.markdown)


def test_a_new_draft_run_that_clears_the_ticks_shows_unticked_boxes(cid):
    for k in KEYS:
        draft.mark_reviewed(cid, 1, k, "Applicant One")
    at = opened(cid)
    assert box(at, cid, "intro").value
    db.kv_set(cid, "reviewed:1", {})  # what draft_ce does when it writes new text
    at.run()
    assert not box(at, cid, "intro").value and not clean_button(at)


def test_the_clean_download_is_listed_in_the_activity_in_plain_words(cid):
    data.log(cid, "download", "ce1clean", 1)
    at = opened(cid)
    assert "Downloaded CE 1 clean (.docx)" in " ".join(m.value for m in at.markdown)


def test_missing_panel_preview_reject_accept_updates_only_the_selected_span(cid):
    from core import outline

    original = "My own paragraph. The test ran in [MISSING: location]."
    outline.save_text(cid, 1, "intro", original)
    [gap], _ = data.missing_info(cid, 1)
    at = opened(cid)
    prefix = f"missing_{cid}_1"
    at.multiselect(key=prefix + "_items").set_value([gap["id"]]).run()
    at.text_area(key=prefix + gap["id"]).set_value("Test City").run()
    at.button(key=prefix + "_preview").click().run()
    assert not at.exception and at.button(key=prefix + "_accept")
    assert outline.load_text(cid, 1, "intro") == original
    at.button(key=prefix + "_reject").click().run()
    assert outline.load_text(cid, 1, "intro") == original
    at.multiselect(key=prefix + "_items").set_value([gap["id"]]).run()
    at.text_area(key=prefix + gap["id"]).set_value("Test City").run()
    at.button(key=prefix + "_preview").click().run()
    at.button(key=prefix + "_accept").click().run()
    assert not at.exception and outline.load_text(cid, 1, "intro") == original.replace("[MISSING: location]", "Test City")
    assert "Test City" in " ".join(m.value for m in opened(cid).markdown)


def test_missing_panel_prefills_the_suggestion_and_writes_only_what_the_applicant_accepts(cid):
    from core import outline

    original = "The test ran in [MISSING: location]."
    outline.save_text(cid, 1, "intro", original)
    db.kv_set(cid, "evidence:1", {"project_id": projects.for_ce(cid, 1)["id"], "files": [
        {"file": "report.txt", "text": "Location: Test City"}]})
    [gap], _ = data.missing_info(cid, 1)
    assert gap["suggestion"] == "Test City"
    at = opened(cid)
    prefix = f"missing_{cid}_1"
    at.multiselect(key=prefix + "_items").set_value([gap["id"]]).run()
    assert at.text_area(key=prefix + gap["id"]).value == "Test City"  # the suggestion is in the box
    assert any("Suggested from your project files" in c.value for c in at.caption)
    assert outline.load_text(cid, 1, "intro") == original  # but nothing is written yet
    at.text_area(key=prefix + gap["id"]).set_value("Test City, Nepal").run()  # the applicant edits it
    at.button(key=prefix + "_preview").click().run()
    at.button(key=prefix + "_accept").click().run()
    assert not at.exception and outline.load_text(cid, 1, "intro") == "The test ran in Test City, Nepal."
