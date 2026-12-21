"""Reviewed working copy: only after every section is ticked as read and restated, no review lines, the draft
note and every blank stay. Temp DB, synthetic fake client only."""
import re

import pytest
from docx import Document
from docx.enum.text import WD_COLOR_INDEX

from core import db, draft, export, templates

KEYS = [s["key"] for s in templates.SECTIONS]
MISSING = "[MISSING: test date]"


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path / "data")
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "data" / "app.db")
    c = db.create_case("TS-0001")
    for k in KEYS:
        text = f"First paragraph of {k}.\n\nSecond paragraph of {k}."
        if k == "problems":
            text += f"\n\nThe test was run on {MISSING} with a fixture."
        if k == "pea":
            text += "\n\n[FIGURE 1: Test rig photo. Source: the client's own file, to be chosen]"
        db.kv_set(c, f"section:1:{k}", {"text": text})
    return c


def tick_all(c, by="Applicant One"):
    for k in KEYS:
        draft.mark_reviewed(c, 1, k, by)


def paras(path):
    return Document(path).paragraphs


def test_blockers_name_the_sections_not_ticked_yet(cid):
    assert export.reviewed_blockers(cid, 2) == ["Career Episode 2 has no draft yet."]
    draft.mark_reviewed(cid, 1, "intro", "Applicant One")
    [why] = export.reviewed_blockers(cid, 1)
    assert templates.SECTIONS[1]["label"] in why and templates.SECTIONS[0]["label"] not in why
    tick_all(cid)
    assert export.reviewed_blockers(cid, 1) == [] and export.clean_blockers(cid, 1)


def test_an_empty_section_cannot_be_ticked_into_a_clean_file(cid):
    tick_all(cid)
    db.kv_set(cid, "section:1:summary", {"text": ""})
    assert export.reviewed_blockers(cid, 1) and "Summary" in export.reviewed_blockers(cid, 1)[0]


def test_no_clean_file_until_every_section_is_ticked(cid):
    for k in KEYS[:-1]:
        draft.mark_reviewed(cid, 1, k, "Applicant One")
    with pytest.raises(ValueError, match="has not ticked"):
        export.export_ce(cid, 1, reviewed=True)
    assert not (db.case_dir(cid) / "output" / "CE1_clean.docx").exists()


def test_unticking_a_section_blocks_the_clean_file_again(cid):
    tick_all(cid)
    assert export.export_ce(cid, 1, reviewed=True).name == "CE1_reviewed.docx"
    draft.unmark_reviewed(cid, 1, "pea")
    assert "pea" not in draft.sections_reviewed(cid, 1) and len(draft.sections_reviewed(cid, 1)) == len(KEYS) - 1
    with pytest.raises(ValueError):
        export.export_ce(cid, 1, reviewed=True)
    assert draft.unmark_reviewed(cid, 1, "not-ticked") == draft.sections_reviewed(cid, 1)  # harmless


def test_the_clean_file_has_no_review_lines_but_keeps_note_blanks_and_numbers(cid):
    tick_all(cid)
    p = [x.text for x in paras(export.export_ce(cid, 1, reviewed=True))]
    assert p[0] == draft.DRAFT_NOTE and p[1] == "Career Episode 1"  # the applicant still restates it in their own words
    assert not any(x.startswith(("REVIEW REQUIRED", "Review summary")) for x in p)
    assert re.match(r"Read and confirmed section by section by the applicant \(Applicant One\), last on \d{4}-\d\d-\d\d\.", p[2])
    assert "Still open (yellow below): 1 blank(s), 1 figure slot(s)." in p[2]
    nums = [int(x.split(".")[0]) for x in p if re.match(r"^\d+\. ", x)]
    assert nums == list(range(1, len(nums) + 1))
    runs = [r for x in paras(export.export_ce(cid, 1, reviewed=True)) for r in x.runs if r.font.highlight_color]
    assert {r.text for r in runs if "[" in r.text} >= {MISSING, "[FIGURE 1: Test rig photo. Source: the client's own file, to be chosen]"}
    assert {r.font.highlight_color for r in runs} == {WD_COLOR_INDEX.YELLOW}


def test_a_complete_draft_has_no_open_line_and_the_normal_file_is_unchanged(cid):
    for k in ("problems", "pea"):
        db.kv_set(cid, f"section:1:{k}", {"text": f"Only text for {k}."})
    tick_all(cid, "Applicant Two")
    clean = [x.text for x in paras(export.export_ce(cid, 1, reviewed=True))]
    assert "Still open" not in clean[2] and "Applicant Two" in clean[2]
    normal = [x.text for x in paras(export.export_ce(cid, 1))]  # the plain export keeps its review summary
    assert normal[2].startswith("Review summary:") and export.export_ce(cid, 1).name == "CE1.docx"
    assert (db.case_dir(cid) / "output" / "CE1_reviewed.docx").exists()


def test_the_zip_and_the_pack_never_contain_the_clean_file(cid):
    tick_all(cid)
    export.export_ce(cid, 1, reviewed=True)
    import zipfile
    assert zipfile.ZipFile(export.export_all(cid)).namelist() == ["CE1.docx"]
    assert not {"CE1_clean.docx", "CE1_reviewed.docx"} & set(zipfile.ZipFile(export.export_pack(cid) / "pack.zip").namelist())
