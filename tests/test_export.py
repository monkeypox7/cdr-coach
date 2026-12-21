"""Export tests. SYNTHETIC fake client only; db is redirected to tmp_path."""
import csv
import re
import zipfile

import pytest
from docx import Document
from docx.enum.text import WD_COLOR_INDEX

from core import db, draft, export, rules, templates

FIGURE = "[FIGURE 1: Test rig photo from the client file]"
MISSING = "[MISSING: test date]"
PACK = {"CE1.docx", "CE2.docx", "CE3.docx", "sources.csv", "profile_summary.md", "checks_report.md"}


@pytest.fixture
def case(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path / "data")
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "data" / "app.db")
    cid = db.create_case("TS-0001")
    for n in (1, 2, 3):
        for s in templates.SECTIONS:
            text = f"First paragraph of {s['key']} in episode {n}.\n\nSecond paragraph of {s['key']}."
            if n == 1 and s["key"] == "pea":
                text += f"\n\n{FIGURE}"
            if n == 1 and s["key"] == "problems":
                text += f"\n\nThe test was run on {MISSING} with a fixture."
            db.kv_set(cid, f"section:{n}:{s['key']}", {"text": text})
    db.kv_set(cid, "profile", {
        "education": [{"university": "Test University", "level": "bachelor", "program": "Mechanical", "start_year": 2016,
                       "end_year": 2020}],
        "cv": {"employment": [{"employer": "Test Works Ltd", "title": "Junior Engineer", "start": "2021-01", "end": "present"}]},
        "letters": [{"type": "reference", "employer": "Test Works Ltd", "start": "2021-01", "end": "2024-01",
                     "job_title": "Junior Engineer", "duties_count": 5,
                     "checklist": {"letterhead": True, "pay_rate": False, "stamp": None}}],
        "confirmed": True})
    with db.conn() as c:
        c.execute("INSERT INTO sources(case_id,type,title,authors,year,doi,used_in,verified,verified_by) "
                  "VALUES(?,?,?,?,?,?,?,?,?)",
                  (cid, "paper", "Synthetic paper on testing", "A. Tester", 2020, "10.1000/test1",
                   '[{"ce": 1, "section": "pea"}]', 1, "Reviewer One"))
        c.execute("INSERT INTO sources(case_id,type,title,url,used_in,verified) VALUES(?,?,?,?,?,?)",
                  (cid, "standard", "IS 800 Synthetic Code", "https://example.invalid/is800",
                   '[{"ce": 1, "section": "codes"}, {"ce": 2, "section": "codes"}]', 0))
    return cid


def _paras(path):
    return Document(path).paragraphs


def test_ce_note_title_numbering_and_references(case):
    paras = [p.text for p in _paras(export.export_ce(case, 1))]
    assert paras[0] == draft.DRAFT_NOTE
    assert paras[1] == "Career Episode 1"
    nums = [int(p.split(".")[0]) for p in paras if re.match(r"^\d+\. ", p)]
    assert nums == list(range(1, len(nums) + 1))
    assert len(nums) == len(rules.number_paragraphs(export.ce_sections(case, 1)))
    refs = paras[paras.index("References") + 1:]
    assert "A. Tester (2020). Synthetic paper on testing. https://doi.org/10.1000/test1" in refs
    assert "IS 800 Synthetic Code. https://example.invalid/is800 (unverified)" in refs


def test_control_characters_in_a_blank_never_break_the_review_line(case):
    """The REVIEW REQUIRED line quotes the blank's text, so it must be cleaned too (also lone surrogates and U+FFFE)."""
    db.kv_set(case, "section:1:pea", {"text": "Before. [MISSING: the angle 90\x00 and a\ufffe fact]\n\nLone \ud800 mark."})
    paras = [p.text for p in _paras(export.export_ce(case, 1))]
    assert any(p.startswith("REVIEW REQUIRED") and "\x00" not in p for p in paras)


def test_stray_control_characters_never_break_the_word_file(case):
    """A NUL or form feed (from a pasted or extracted text) cannot live in a Word file; it must be dropped, not crash the export."""
    db.kv_set(case, "section:1:pea", {"text": "Before\x00 the test.\x0c Second line.\n\nAfter\x01 it."})
    with db.conn() as c:
        c.execute("UPDATE sources SET title=? WHERE title LIKE 'Synthetic paper%'", ("Synthetic\x00 paper",))
    paras = [p.text for p in _paras(export.export_ce(case, 1))]
    assert any(re.fullmatch(r"\d+\. Before the test\. Second line\.", p) for p in paras)
    assert any(re.fullmatch(r"\d+\. After it\.", p) for p in paras)
    assert "A. Tester (2020). Synthetic paper. https://doi.org/10.1000/test1" in paras


def test_references_only_for_linked_sources(case):
    ce2 = [p.text for p in _paras(export.export_ce(case, 2))]
    assert ce2[ce2.index("References") + 1:] == ["IS 800 Synthetic Code. https://example.invalid/is800 (unverified)"]
    assert "References" not in [p.text for p in _paras(export.export_ce(case, 3))]


def test_draft_note_is_first_small_italic_paragraph_of_every_ce(case):
    for n in export.CE_NOS:
        first = _paras(export.export_ce(case, n))[0]
        assert first.text == draft.DRAFT_NOTE
        assert all(r.italic and r.font.size.pt <= 9 for r in first.runs)


def test_figure_and_missing_are_both_highlighted_yellow_with_text_kept(case):
    paras = _paras(export.export_ce(case, 1))
    runs = [r for p in paras for r in p.runs if r.font.highlight_color]
    fig = [r for r in runs if r.text == FIGURE]
    miss = [r for r in runs if r.text == MISSING]
    assert fig and fig[0].font.highlight_color == WD_COLOR_INDEX.YELLOW  # alt text "Test rig photo..." stays visible
    assert miss and miss[0].font.highlight_color == WD_COLOR_INDEX.YELLOW
    assert {r.font.highlight_color for r in runs} == {WD_COLOR_INDEX.YELLOW}
    plain = [r for p in paras for r in p.runs if not r.font.highlight_color]
    assert not any("[FIGURE" in r.text or "[MISSING" in r.text for r in plain)  # nothing left unmarked


def test_empty_section_gets_a_missing_mark(case):
    label = templates.SECTIONS[2]["label"]
    db.kv_set(case, f"section:2:{templates.SECTIONS[2]['key']}", {"text": ""})
    runs = [r for p in _paras(export.export_ce(case, 2)) for r in p.runs if r.font.highlight_color]
    assert any(r.text == f"[MISSING: {label} text]" for r in runs)


def test_pack_is_never_blocked_and_lists_unticked_gates(case):
    for reason in (None, "   ", "TL approved by phone"):  # reason is accepted and not needed
        out = export.export_pack(case, reason)
    report = (out / "checks_report.md").read_text(encoding="utf-8")
    for name in export.GATE_NAMES.values():
        assert f"- {name}: Not ticked" in report
    assert "TL approved by phone" not in report
    assert set(zipfile.ZipFile(out / "pack.zip").namelist()) == PACK
    assert {p.name for p in out.iterdir()} == PACK | {"pack.zip"}
    assert all(not g["signed"] and g["text"] == "Not ticked" for g in export.gate_status(case))


def test_pack_with_signed_gates(case):
    for g in db.GATES:
        db.gate_set(case, g, "Reviewer One", "checked")
    db.usage_add(case, "outline", "test-model", 100, 50)
    out = export.export_pack(case)
    report = (out / "checks_report.md").read_text(encoding="utf-8")
    assert "Not ticked" not in report
    assert f"- Final check: Signed by Reviewer One on {db.now()[:10]} (checked)" in report
    assert "## Career Episode 3" in report
    assert "2 sources, 1 unverified." in report
    assert "| outline | test-model | 1 | 100 | 50 |" in report
    with open(out / "sources.csv", newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert list(rows[0]) == export.SOURCE_COLS
    assert [r["verified"] for r in rows] == ["yes", "no"]
    profile = (out / "profile_summary.md").read_text(encoding="utf-8")
    assert "Test University" in profile and "Test Works Ltd" in profile
    assert "letterhead: yes, pay_rate: NO, stamp: unchecked" in profile


def test_pack_skips_ces_without_text(case):
    for s in templates.SECTIONS:
        db.kv_set(case, f"section:3:{s['key']}", {"text": ""})
    out = export.export_pack(case)
    assert not (out / "CE3.docx").exists()
    assert set(zipfile.ZipFile(out / "pack.zip").namelist()) == PACK - {"CE3.docx"}


def test_export_all_zips_the_ces_that_have_text(case):
    path = export.export_all(case)
    assert path == db.case_dir(case) / "output" / "career_episodes.zip"
    with zipfile.ZipFile(path) as z:
        assert set(z.namelist()) == {"CE1.docx", "CE2.docx", "CE3.docx"}
        z.extract("CE2.docx", path.parent / "unzipped")
    assert _paras(path.parent / "unzipped" / "CE2.docx")[0].text == draft.DRAFT_NOTE
    for s in templates.SECTIONS:
        db.kv_set(case, f"section:3:{s['key']}", {"text": ""})
    assert set(zipfile.ZipFile(export.export_all(case)).namelist()) == {"CE1.docx", "CE2.docx"}


def test_export_all_without_any_text_raises(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path / "data")
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "data" / "app.db")
    cid = db.create_case("TS-0002")
    with pytest.raises(ValueError, match="No Career Episode"):
        export.export_all(cid)


def test_a_lost_symbol_is_saved_as_a_visible_blank(case):
    """A NUL from the model (a degree sign that did not arrive) must not be stored; it becomes a [MISSING: ...] blank."""
    from core import outline
    outline.save_text(case, 1, "pea", "The beam turned 10\x00 under load.")
    saved = outline.load_text(case, 1, "pea")
    assert "\x00" not in saved and "10[MISSING: a symbol was lost here" in saved
    assert any("symbol was lost" in p.text for p in _paras(export.export_ce(case, 1)))
