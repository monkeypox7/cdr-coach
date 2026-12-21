"""PowerPoint, Excel and plain-text uploads: read locally as text, nothing lost, no paid call on an empty file.
SYNTHETIC files only (built by tests/fixtures/make_office.py)."""
import io
import os
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent / "fixtures"))
import make_office  # noqa: E402

from core import db, extract, figures, llm, projects  # noqa: E402


def png():
    buf = io.BytesIO()
    Image.frombytes("RGB", (100, 100), os.urandom(100 * 100 * 3)).save(buf, "PNG")  # noisy: above the figure size floor
    return buf.getvalue()


def save(tmp_path, name, blob):
    p = tmp_path / name
    p.write_bytes(blob)
    return p


@pytest.fixture
def tmpdb(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path / "data")
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "data" / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()


DECK = [
    {"text": ["Pump skid redesign"], "table": [["Item", "Value"], ["Flow", "12 L/s"]], "notes": ["Mention the 3 bar margin"],
     "chart": ("Pressure test", "Run A", [1, 2, 3], [4, 5, 6])},
    {"text": ["Scope"], "diagram": ["Node A", "Node B"], "twice": "Only once"},
    {"picture": ("Pump skid layout drawing", None)},
]


def deck(order=None):
    slides = [dict(s) for s in DECK]
    slides[2]["picture"] = ("Pump skid layout drawing", png())
    return make_office.pptx(slides, order)


# ---- PowerPoint ----------------------------------------------------------------
def test_pptx_keeps_text_tables_notes_charts_and_diagrams(tmp_path):
    r = extract.file_text(save(tmp_path, "deck.pptx", deck()))
    t = r["text"]
    assert not r["scanned"]
    assert "[Slide 1]\nPump skid redesign" in t
    assert "Item | Value" in t and "Flow | 12 L/s" in t, "a table row stays a row"
    assert "Speaker notes:\nMention the 3 bar margin" in t
    assert "7" not in t.splitlines(), "the slide number box of the notes page is not content"
    assert "Chart text: Pressure test" in t and "Chart series: Run A | x: 1, 2, 3 | y: 4, 5, 6" in t
    assert "Node A" in t and "Node B" in t, "diagram (SmartArt) text"
    assert t.count("Only once") == 1, "the fallback copy of an alternate-content block is not read twice"
    assert len(r["pages"]) == 3 and r["pages"][2] == "" and "[Slide 3]" not in t, "a picture-only slide keeps its number, adds no text"


def test_pptx_follows_the_presentation_order_not_the_file_names(tmp_path):
    t = extract.file_text(save(tmp_path, "deck.pptx", deck(order=[2, 1, 3])))["text"]
    assert t.index("[Slide 1]\nScope") < t.index("[Slide 2]\nPump skid redesign")


def test_pptx_with_only_pictures_has_no_text_and_is_listed_as_unread(tmp_path):
    p = save(tmp_path, "shots.pptx", make_office.pptx([{"picture": ("x", png())}]))
    r = extract.file_text(p)
    assert r["text"] == "" and not r["scanned"]
    assert projects._read_file({"path": str(p)}) == ("", None)


def test_a_broken_pptx_is_unreadable_not_a_crash(tmp_path):
    p = save(tmp_path, "bad.pptx", b"not a zip")
    assert projects._read_file({"path": str(p)}) == ("", None)


def test_pptx_pictures_come_with_the_slide_words_for_figure_matching(tmp_path):
    p = save(tmp_path, "deck.pptx", deck())
    found = figures._scan(p)
    assert len(found) == 1
    evidence, loader = found[0]
    assert "Pump skid layout drawing" in evidence and "deck" in evidence
    data, ext = loader()
    assert ext == ".png" and figures._load(loader) == (data, ".png")


# ---- Excel ---------------------------------------------------------------------
SHEETS = {"Test data": [["Load (kN)", "Date"], [12.5, ("date", 44075)], ["note", None, "after gap"],
                        [("formula", "A2*2"), ("custom", 44075)]],
          "Empty": [[]], "Second": [["only"]]}


def test_xlsx_keeps_every_sheet_cell_position_date_and_formula(tmp_path):
    r = extract.file_text(save(tmp_path, "calc.xlsx", make_office.xlsx(SHEETS)))
    assert r["text"] == ("[Sheet: Test data]\nLoad (kN) | Date\n12.5 | 2020-09-01\nnote |  | after gap\n=A2*2 | 2020-09-01\n\n"
                         "[Sheet: Second]\nonly")
    assert len(r["pages"]) == 3 and r["pages"][1] == "", "an empty sheet adds no text"


def test_xlsx_rows_over_the_limit_are_counted_not_dropped_silently(tmp_path, monkeypatch):
    monkeypatch.setattr(extract, "MAX_SHEET_ROWS", 2)
    p = save(tmp_path, "long.xlsx", make_office.xlsx({"S": [[f"r{i}"] for i in range(5)]}))
    assert extract.file_text(p)["text"] == "[Sheet: S]\nr0\nr1\n[3 more rows not read]"


# ---- plain text, CSV -------------------------------------------------------------
def test_text_files_keep_accents_and_units_whatever_the_encoding(tmp_path):
    assert extract.file_text(save(tmp_path, "a.csv", "temp,\xb0C\n20,1".encode("cp1252")))["text"] == "temp,\xb0C\n20,1"
    assert extract.file_text(save(tmp_path, "b.md", "caf\xe9".encode("utf-8-sig")))["text"] == "caf\xe9", "no BOM left in the text"
    assert extract.file_text(save(tmp_path, "c.tsv", "a\tb\n1\t2".encode("utf-16")))["text"] == "a\tb\n1\t2"


def test_every_upload_type_has_a_reader():
    assert set(extract.UPLOAD_TYPES) == {"pdf", "docx", "pptx", "xlsx", "csv", "tsv", "md", "txt", "jpg", "jpeg", "png"}
    for t in extract.UPLOAD_TYPES:
        assert t == "pdf" or "." + t in extract.TEXT_TYPES | extract.IMAGE_TYPES


def test_project_files_of_the_new_types_give_text_never_a_file_part(tmp_path):
    for name, blob in (("deck.pptx", deck()), ("calc.xlsx", make_office.xlsx(SHEETS))):
        text, attach = projects._read_file({"path": str(save(tmp_path, name, blob))})
        assert text and attach is None, name


# ---- no paid call on nothing --------------------------------------------------------
def test_an_empty_file_is_flagged_and_never_sent_to_the_model(tmp_path, tmpdb, monkeypatch):
    calls = []
    monkeypatch.setattr(llm, "call", lambda *a, **k: calls.append(a) or {})
    cid = db.create_case("TS-0001")
    db.add_file(cid, "resume", "cv.pptx", make_office.pptx([{"picture": ("x", png())}]))
    profile = extract.build_profile(cid)
    assert calls == []
    assert any("cv.pptx" in f["message"] and "no readable text" in f["message"] for f in profile["flags"])
