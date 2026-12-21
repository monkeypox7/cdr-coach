"""Preview of PowerPoint, Excel and CSV files on the Documents page. Synthetic files only. Run on its own with the
other ui_next tests (ui and ui_next each have a data.py):  .venv\\Scripts\\python.exe -m pytest ui_next -q"""
import sys
from pathlib import Path

import pytest

UI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(UI))
sys.path.insert(0, str(UI.parent / "tests" / "fixtures"))
import data  # noqa: E402
import make_office  # noqa: E402
from core import db  # noqa: E402


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()
    return db.create_case("TS-0001")


def put(case_id, name, blob):
    db.add_file(case_id, "project", name, blob, None)
    return next(f["path"] for f in db.list_files(case_id) if f["filename"] == name)


def test_office_and_csv_files_preview_as_the_text_the_app_reads(cid):
    deck = make_office.pptx([{"text": ["Pump skid redesign"], "notes": ["Mention the margin"]}])
    got = data.preview(cid, put(cid, "deck.pptx", deck))
    assert got["kind"] == "text" and "Pump skid redesign" in got["text"] and "Mention the margin" in got["text"]
    got = data.preview(cid, put(cid, "calc.xlsx", make_office.xlsx({"S": [["Load", "kN"], ["a", 1]]})))
    assert got["kind"] == "text" and "Load | kN" in got["text"]
    assert "20,1" in data.preview(cid, put(cid, "t.csv", b"temp,C\n20,1"))["text"]


def test_a_picture_only_deck_says_why_there_is_no_text(cid):
    got = data.preview(cid, put(cid, "shots.pptx", make_office.pptx([{"text": []}])))
    assert got["kind"] == "none" and "no text" in got["why"]


def test_the_upload_boxes_accept_the_new_types():
    assert {"pptx", "xlsx", "csv"} <= set(data.UPLOAD_TYPES)
