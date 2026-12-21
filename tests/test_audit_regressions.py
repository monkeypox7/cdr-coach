"""Synthetic regression cases for document extraction and numerical checks."""
import io
import os

from docx import Document
from PIL import Image

from core import db, draft, export, extract, figures, outline, pipeline, projects, templates, verify


def test_mixed_pdf_is_sent_as_document(monkeypatch, tmp_path):
    class Page:
        def __init__(self, text):
            self.text = text

        def extract_text(self):
            return self.text

    class Reader:
        def __init__(self, path):
            self.pages = [Page("Text-rich page. " * 30), Page("")]

    monkeypatch.setattr(extract, "PdfReader", Reader)
    result = extract.file_text(tmp_path / "mixed.pdf")
    assert result["scanned"] is True
    assert len(result["pages"]) == 2


def test_signed_and_parenthesized_equations_are_checked():
    for text in ("(12 + 8) / 2 = 15", "-10 + 5 = -4"):
        assert verify.calc_findings({"pea": text}), text
    for text in ("(12 + 8) / 2 = 10", "-10 + 5 = -5"):
        assert not verify.calc_findings({"pea": text}), text


def test_review_confirmation_tracks_section_text(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    cid = db.create_case("TS-8111")
    for s in templates.SECTIONS:
        outline.save_text(cid, 1, s["key"], "Original text.")
        draft.mark_reviewed(cid, 1, s["key"], "Applicant")
    assert not export.reviewed_blockers(cid, 1)
    outline.save_text(cid, 1, "intro", "Edited text.")
    assert "intro" not in draft.sections_reviewed(cid, 1)
    assert export.reviewed_blockers(cid, 1)
    assert "intro" in db.kv_get(cid, "reviewed:1")  # preserve the old record
    draft.mark_reviewed(cid, 1, "intro", "Applicant")
    assert not export.reviewed_blockers(cid, 1)


def test_legacy_review_tick_requires_fresh_confirmation(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    cid = db.create_case("TS-8112")
    outline.save_text(cid, 1, "intro", "Text.")
    db.kv_set(cid, "reviewed:1", {"intro": {"by": "Applicant", "at": "2026-01-01"}})
    assert "intro" not in draft.sections_reviewed(cid, 1)
    assert db.kv_get(cid, "reviewed:1")["intro"]["by"] == "Applicant"


def test_unavailable_placed_picture_is_reported_open(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    cid = db.create_case("TS-8113")
    outline.save_text(cid, 1, "pea", "[FIGURE 1: Test rig photo]")
    db.kv_set(cid, "figures:1", {"1": {"path": str(tmp_path / "removed.png"), "index": 0}})
    assert any("Figure 1" in f["reason"] for f in draft.review_flags(cid, 1)["pea"])


def test_offline_upload_to_reviewed_docx(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    cid = extract.create_demo_case()  # uploads synthetic transcript, CV and project files
    result = pipeline.generate_all(cid, "Role: Student designer\nSteps: Designed the grip", "Applicant")
    assert result[1]["ok"], result
    assert db.kv_get(cid, "profile") and db.kv_get(cid, "facts:1")
    assert any(outline.load_text(cid, 1, s["key"]) for s in templates.SECTIONS)
    normal = Document(export.export_ce(cid, 1))
    assert normal.paragraphs[0].text == draft.DRAFT_NOTE
    for section in templates.SECTIONS:
        draft.mark_reviewed(cid, 1, section["key"], "Applicant")
    reviewed = Document(export.export_ce(cid, 1, reviewed=True))
    assert any("Read and confirmed" in p.text for p in reviewed.paragraphs)
    assert export.clean_blockers(cid, 1)  # the synthetic draft still has unresolved content


def test_figure_from_another_project_is_not_matched(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    cid = db.create_case("TS-8114")
    data = io.BytesIO()
    Image.frombytes("RGB", (120, 120), os.urandom(120 * 120 * 3)).save(data, "PNG")
    image = db.add_file(cid, "project", "pump_stress_plot.png", data.getvalue())
    mine = projects.add_manual_candidate(cid, "Bridge", "client", "own project", "academic")
    projects.add_manual_candidate(cid, "Pump", "client", "own project", "own_file", file_id=image["id"])
    projects.assign(cid, {1: mine["id"]})
    outline.save_text(cid, 1, "pea", "[FIGURE 1: Pump stress plot]")
    assert figures.place(cid, 1) == {}
