"""End-to-end seam test: demo case -> profile -> G1 -> projects -> facts -> G2 -> sections -> G3/G4 -> export.
Offline mock mode, temp DB, fake client only."""
import zipfile

import pytest
from docx import Document

from core import db, draft, export, extract, facts, outline, projects, rules, templates


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()
    return extract.create_demo_case()


FACTS = {"fields": {
    "title": "Tensile test of a specimen", "location": "Sample Institute, City", "duration": "Jan 2020 - Jun 2020",
    "role": "Student designer", "team": "solo", "organisation": "Sample Institute of Technology",
    "tools": ["CAD software", "FEA software"], "parameters": ["Length chosen by me"], "steps": ["Designed", "Analysed"],
    "results": ["Stress below yield"], "creative_idea": "Used a tapered grip",
    "problems": ["Problem: mesh failed | Cause: sharp edge | Fix: added fillet",
                 "Problem: slip in grip | Cause: smooth jaw | Fix: knurled jaw"],
    "standards": ["IS 1608", "ISO 6892-1"]}}


def test_full_flow(cid):
    profile = extract.build_profile(cid)
    assert profile["education"] and profile["cv"]["employment"]
    profile["confirmed"] = True
    db.kv_set(cid, "profile", profile)
    db.gate_set(cid, "G1", "TL")

    plist = projects.find_candidates(cid)
    assert all(p["evidence"] for p in plist)  # nothing without client evidence
    for i in range(max(0, 3 - len(plist))):
        projects.add_manual_candidate(cid, f"Client described project {i}", "told by client", "client said so", "academic")
    ids = [p["id"] for p in projects.load(cid)][:3]
    projects.assign(cid, {1: ids[0], 2: ids[1], 3: ids[2]})
    assert projects.readiness(projects.load(cid))[0]

    assert facts.g2_blockers(cid)  # blocked until facts + attestation exist
    for n in (1, 2, 3):
        facts.save_facts(cid, n, FACTS)
        facts.attest(cid, n, "Test Client One")
    assert facts.g2_blockers(cid) == []
    db.gate_set(cid, "G2", "TL")

    assert "[MISSING" in outline.outline_for_section(cid, 1, "pea") or outline.outline_for_section(cid, 1, "pea")
    for n in (1, 2, 3):
        for s in templates.SECTIONS:
            outline.save_text(cid, n, s["key"], "I worked on this part myself.\n\n[FIGURE 1: own CAD screenshot]")
    assert rules.check_ce(export.ce_sections(cid, 1))  # short text must raise findings

    out = export.export_pack(cid)  # the review ticks are optional: export works with none ticked
    assert "- Final check: Not ticked" in (out / "checks_report.md").read_text(encoding="utf-8")
    db.gate_set(cid, "G3", "TL")
    db.gate_set(cid, "G4", "TL")
    out = export.export_pack(cid)
    assert "- Final check: Signed by TL on" in (out / "checks_report.md").read_text(encoding="utf-8")
    for name in ("CE1.docx", "CE2.docx", "CE3.docx", "sources.csv", "checks_report.md", "profile_summary.md", "pack.zip"):
        assert (out / name).exists(), name
    assert Document(str(out / "CE1.docx")).paragraphs[0].text == draft.DRAFT_NOTE
    assert "CE1.docx" in zipfile.ZipFile(out / "pack.zip").namelist()
    assert zipfile.ZipFile(export.export_all(cid)).namelist() == ["CE1.docx", "CE2.docx", "CE3.docx"]
