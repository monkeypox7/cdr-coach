"""Phase 1 one-call run: documents + details -> facts -> 3 drafts. Offline mock mode, temp DB, fake client only."""
import pytest

from core import db, draft, export, extract, facts, facts_fill, outline, pipeline, projects, rules

DETAILS = """Role: Student designer
Tools and software: CAD software; FEA software
Standards: IS 1608; ISO 6892-1
Solo or team: solo
Organisation: Sample Institute of Technology
Steps: Designed the grip; Ran the analysis
Results: Stress stayed below yield
Problems: Mesh failed near an edge"""


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()
    return extract.create_demo_case()


def _three_projects(cid):
    for i in range(1, 4):
        projects.add_manual_candidate(cid, f"Client described project {i}", "told by client", "client said so",
                                      "academic")


def test_needs_name_and_documents(cid, tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="name"):
        pipeline.generate_all(cid, DETAILS, attested_by=" ")
    empty = db.create_case("TS-0099")
    with pytest.raises(ValueError, match="transcript"):
        pipeline.generate_all(empty, DETAILS, attested_by="TL")


def test_demo_case_gives_marked_drafts(cid):
    _three_projects(cid)
    seen = []
    res = pipeline.generate_all(cid, DETAILS, "Test Lead", on_progress=lambda label, frac: seen.append((label, frac)))
    assert set(res) == {1, 2, 3}
    assert all(r["ok"] for r in res.values()), res
    assert seen[-1] == ("Done", 1.0) and all(0 <= f <= 1 for _, f in seen)
    assert [f for _, f in seen] == sorted(f for _, f in seen)  # progress never goes backwards
    for n, r in res.items():
        text = "\n".join(outline.load_text(cid, n, k) for k in rules.KEYS)
        assert "[FIGURE 1:" in text and "Source:" in text  # a figure slot with alt text
        assert "[MISSING:" in text  # facts the documents do not give stay visible blanks
        assert facts.get_facts(cid, n)["attested_by"] == "Test Lead"
        assert r["still_missing"] and r["sections"] and r["thin"]
    # facts only from what the client gave: the details text is copied, nothing else is added
    f = facts.get_facts(cid, 1)["fields"]
    assert f["tools"] == ["CAD software", "FEA software"] and f["role"] == "Student designer"
    assert f["location"] == "" and f["duration"] == ""
    # export works with no review tick at all
    assert export.export_ce(cid, 1).exists()


def test_fewer_than_three_projects_are_skipped_not_padded(cid):
    res = pipeline.generate_all(cid, DETAILS, "Test Lead")
    done = [n for n, r in res.items() if r["ok"]]
    skipped = [n for n, r in res.items() if not r["ok"]]
    real = sum(1 for p in projects.load(cid) if p["evidence"])
    assert len(done) == min(3, real)
    for n in skipped:
        assert "project" in res[n]["skipped"].lower()
        assert not outline.load_text(cid, n, "intro").strip()


def test_figure_slots_are_numbered_across_the_episode(cid):
    _three_projects(cid)
    pipeline.generate_all(cid, DETAILS, "Test Lead")
    texts = "\n".join(outline.load_text(cid, 1, k) for k in rules.KEYS)
    nums = [int(m.group(1)) for m in rules._FIGURE.finditer(texts)]
    assert nums == list(range(1, len(nums) + 1)) and len(nums) >= 2


def test_fill_never_overwrites_or_invents(cid):
    _three_projects(cid)
    pipeline.analyze(cid, ask=False)
    mine = facts.get_facts(cid, 1)
    mine["fields"]["role"] = "Role the client wrote"
    facts.save_facts(cid, 1, mine)
    out = facts_fill.fill_facts(cid, 1, "Role: something else\nTools: a drill")
    f = facts.get_facts(cid, 1)["fields"]
    assert f["role"] == "Role the client wrote" and f["tools"] == ["a drill"]
    assert "Your role" not in out["filled"] and "Tools and software" in out["filled"]
    # no text at all: only the project title is copied, nothing is made up
    facts_fill.fill_facts(cid, 2, "")
    f2 = facts.get_facts(cid, 2)["fields"]
    assert f2["title"] and not any(f2[k] for k in ("role", "tools", "steps", "results", "standards", "problems"))


def test_draft_prompt_asks_for_figure_alt_text_and_own_files(cid):
    assert "Source:" in draft.SYSTEM and "never invent a figure" in draft.SYSTEM
    _three_projects(cid)
    pipeline.analyze(cid, ask=False)
    project = projects.for_ce(cid, 1)
    prompt = draft._prompt(["org_chart"], project, facts.get_facts(cid, 1), {}, [], ["pump_design.pdf"])
    assert "CLIENT'S OWN FILES" in prompt and "pump_design.pdf" in prompt


@pytest.mark.mech
def test_review_flags_and_the_word_file_show_the_same_marks(cid):
    from docx import Document
    from docx.enum.text import WD_COLOR_INDEX
    _three_projects(cid)
    pipeline.generate_all(cid, DETAILS, "Test Lead")
    flags = draft.review_flags(cid, 1)
    assert flags and all(v for v in flags.values())
    assert any(f["reason"].startswith("Missing: ") and f["level"] == "high" for v in flags.values() for f in v)
    # a ticked section is not flagged, unless a [MISSING] blank is still in it
    outline.save_text(cid, 1, "codes", "I followed IS 1608 and ISO 6892-1 in this project.")
    draft.mark_reviewed(cid, 1, "codes", "Test Lead")
    assert "codes" not in draft.review_flags(cid, 1)
    outline.save_text(cid, 1, "codes", "I followed IS 1608. [MISSING: one more standard]")
    assert draft.review_flags(cid, 1)["codes"][0] == {"level": "high", "reason": "Missing: one more standard"}
    outline.save_text(cid, 1, "creative", "")
    assert "creative" not in draft.review_flags(cid, 1)  # optional and inapplicable
    outline.save_text(cid, 1, "summary", "")  # a required section still raises a critical flag
    flags = draft.review_flags(cid, 1)
    paras = Document(str(export.export_ce(cid, 1))).paragraphs
    marks = [p for p in paras if p.text.startswith("REVIEW REQUIRED: ")]
    assert len(marks) == len(flags)
    assert "CRITICAL: Not drafted yet" in next(p.text for p in marks if "Not drafted yet" in p.text)
    counts = {lv: sum(f["level"] == lv for v in flags.values() for f in v) for lv in draft.LEVELS}
    assert paras[2].text == ("Review summary: %(critical)d critical, %(high)d high, %(low)d low." % counts)
    assert sum(p.text == draft.DRAFT_NOTE for p in paras) == 1  # the restate-in-your-own-words note appears once
    assert all(p.runs[0].font.highlight_color == WD_COLOR_INDEX.YELLOW for p in marks)
    figure = [r for p in paras for r in p.runs if r.text.startswith("[FIGURE 1:")]
    assert figure and figure[0].font.highlight_color == WD_COLOR_INDEX.YELLOW and "Source:" in figure[0].text


def test_progress_comes_from_the_calling_thread_and_never_goes_back(cid):
    import threading
    _three_projects(cid)
    calls = []
    pipeline.generate_all(cid, DETAILS, "Test Lead",
                          on_progress=lambda label, frac: calls.append((threading.get_ident(), label, frac)))
    assert {t for t, _, _ in calls} == {threading.get_ident()}
    fracs = [f for _, _, f in calls]
    assert fracs == sorted(fracs) and fracs[-1] == 1.0 and all(0 <= f <= 1 for f in fracs)
    labels = [lbl for _, lbl, _ in calls]
    assert all(f"Reading the facts for Career Episode {n}" in labels for n in (1, 2, 3))
    assert all(f"Drafting Career Episode {n} of 3" in labels for n in (1, 2, 3)) and labels[-1] == "Done"


def test_skipped_message_uses_the_right_plural(cid):
    res = pipeline.generate_all(cid, DETAILS, "Test Lead")  # the demo documents hold 2 real projects
    skipped = [r["skipped"] for r in res.values() if not r["ok"]]
    assert skipped and all(m.startswith("Only 2 real projects were found in the documents. Add") for m in skipped)
    fx = db.ROOT / "tests" / "fixtures"  # a client with only a transcript and a CV: the CV names one project
    small = db.create_case("TS-0098")
    for slot, name in extract.DEMO_FILES:
        if slot in ("transcript", "resume"):
            db.add_file(small, slot, name, (fx / name).read_bytes())
    res = pipeline.generate_all(small, "", "Test Lead")
    assert sum(1 for p in projects.load(small) if p["evidence"]) == 1
    skipped = [r["skipped"] for r in res.values() if not r["ok"]]
    assert sum(m.startswith("Only 1 real project was found in the documents. Add") for m in skipped) == 2
    assert res[1]["ok"] and res[1]["thin"]  # thin facts: written with visible blanks, not refused


def test_profile_files_are_read_side_by_side_but_merged_in_file_order(cid, monkeypatch):
    import time
    for name in ("t2.txt", "t3.txt"):
        db.add_file(cid, "transcript", name, b"x")
    names = [f["filename"] for f in db.list_files(cid, "transcript")]

    def slow_first(case_id, f, step, schema, task, mock):
        time.sleep(0.3 if f["filename"] == names[0] else 0.0)  # the first file finishes last
        return {"education": [{"university": f["filename"]}]} if step == "extract_transcript" else mock

    monkeypatch.setattr(extract, "_ask", slow_first)
    profile = extract.build_profile(cid)
    assert [e["university"] for e in profile["education"]] == names


def test_text_layer_is_sent_as_text_and_scanned_files_as_files(cid, monkeypatch, tmp_path):
    pdf = tmp_path / "report.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    f = {"path": str(pdf), "filename": "report.pdf"}
    monkeypatch.setattr(extract, "file_text", lambda p: {"text": "Heat exchanger report. " * 1000,
                                                         "pages": [], "scanned": False})
    text, attach = projects._read_file(f, 500)
    assert attach is None and len(text) == 500 and text.startswith("Heat exchanger")
    monkeypatch.setattr(extract, "file_text", lambda p: {"text": "", "pages": [], "scanned": True})
    assert projects._read_file(f) == ("", (b"%PDF-1.4 fake", "application/pdf"))
    assert projects.text_cap(1) == 12000 and projects.text_cap(40) == 3000 and projects.text_cap(8) == 6000


def test_unread_files_lists_what_could_not_be_read(cid):
    db.add_file(cid, "project", "notes.txt", b"Pump design notes")
    db.add_file(cid, "project", "table.xlsx", b"PK fake")
    db.add_file(cid, "project", "empty.txt", b"   ")
    assert set(projects.unread_files(cid)) == {"table.xlsx", "empty.txt"}


def test_coursework_from_a_transcript_subject_keeps_the_title_blank(cid):
    _three_projects(cid)
    pipeline.analyze(cid, ask=False)
    plist = projects.load(cid)
    for p in plist:
        if p.get("ce_no") == 1:
            p["transcript_only"] = True
    db.kv_set(cid, "projects", plist)
    out = facts_fill.fill_facts(cid, 1, "Role: Student designer")
    assert facts.get_facts(cid, 1)["fields"]["title"] == "" and "Project title" in out["still_missing"]
    facts_fill.fill_facts(cid, 2, "")
    assert facts.get_facts(cid, 2)["fields"]["title"]  # a real project still gets its own title


def test_one_client_picture_ends_up_in_one_episode_only(cid):
    import io
    import os

    from PIL import Image

    from core import figures
    buf = io.BytesIO()
    Image.frombytes("RGB", (100, 100), os.urandom(100 * 100 * 3)).save(buf, "PNG")
    db.add_file(cid, "project", "organisational_position.png", buf.getvalue())  # the offline org chart slot of every CE asks for it
    _three_projects(cid)
    res = pipeline.generate_all(cid, DETAILS, "Test Lead")
    assert all(r["ok"] for r in res.values()), res
    held = [n for n in (1, 2, 3) if figures.placements(cid, n)]
    # A picture linked to another project is unavailable; otherwise at most one CE may hold it.
    assert len(held) <= 1


def test_details_can_limit_the_run_to_one_career_episode(cid):
    _three_projects(cid)
    res = pipeline.generate_all(cid, DETAILS + "\nGenerate only CE 1.", "Test Lead")
    assert res[1]["ok"] and outline.load_text(cid, 1, "intro").strip()
    for n in (2, 3):
        assert res[n]["off"] and not res[n]["ok"] and not outline.load_text(cid, n, "intro").strip()
    with pytest.raises(ValueError, match="skips every Career Episode"):
        pipeline.generate_all(cid, "skip CE 1\nskip CE 2\nskip CE 3", "Test Lead")
    again = pipeline.generate_all(cid, DETAILS, "Test Lead")  # nothing typed this time: all three, the old line is not kept
    assert all(r["ok"] for r in again.values())
