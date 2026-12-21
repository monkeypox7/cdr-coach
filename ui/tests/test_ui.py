"""Phase 1 UI tests. Synthetic demo client only, offline mock mode, throw-away data folder.
Run from the project root:  .venv\\Scripts\\python.exe -m pytest ui -q"""
import io
import sys
import zipfile
from pathlib import Path

import pytest
from docx import Document
from streamlit.testing.v1 import AppTest

UI = Path(__file__).resolve().parents[1]  # the folder holding app.py (ui, or a scratch copy of it)
ROOT = UI.parent
sys.path.insert(0, str(UI))
import data  # noqa: E402
from core import db, draft, extract, facts, outline, projects  # noqa: E402

FIGURE = "[FIGURE 1: Own CAD screenshot of the grip, from the client's project file]"
FACTS = {"fields": {
    "title": "Tensile test of a specimen", "location": "Sample Institute, City", "duration": "Jan 2020 - Jun 2020",
    "role": "Student designer", "team": "solo", "organisation": "Sample Institute of Technology",
    "tools": ["CAD software"], "parameters": ["Length chosen by me"], "steps": ["Designed", "Analysed"],
    "results": ["Stress below yield"], "creative_idea": "Used a tapered grip",
    "problems": ["Problem: mesh failed | Cause: sharp edge | Fix: added fillet"], "standards": ["IS 1608"]}}


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    monkeypatch.delenv("CE_DATA", raising=False)
    db.init_db()


@pytest.fixture
def cid(env):
    """A demo client (code DEMO-0001) that already has 3 drafts and one figure slot."""
    c = extract.create_demo_case()
    prof = extract.build_profile(c)
    prof["confirmed"] = True
    db.kv_set(c, "profile", prof)
    plist = projects.find_candidates(c)
    for i in range(max(0, 3 - len(plist))):
        projects.add_manual_candidate(c, f"Client described project {i}", "told by client", "client said so", "academic")
    ids = [p["id"] for p in projects.load(c)][:3]
    projects.assign(c, {1: ids[0], 2: ids[1], 3: ids[2]})
    for n in (1, 2, 3):
        facts.save_facts(c, n, FACTS)
        facts.attest(c, n, "Test Client One")
    draft.draft_all(c)
    outline.save_text(c, 1, "nature_of_work", outline.load_text(c, 1, "nature_of_work") + "\n\n" + FIGURE)
    return c


def app():
    return AppTest.from_file(str(UI / "app.py"), default_timeout=60).run()


def page(at):
    """All visible text: markdown html, button and input labels."""
    parts = [m.value for m in at.markdown]
    parts += [b.label for b in at.button] + [b.label for b in at.get("download_button")]
    parts += [t.label for t in at.text_input] + [c.label for c in at.checkbox] + [s.label for s in at.selectbox]
    return "\n".join(parts)


def button(at, label):
    return [b for b in at.button if b.label == label][0]


# ---------- data layer ----------

def test_load_marks_blanks_figures_and_numbering(cid):
    ces = data.load(cid)
    assert [c["no"] for c in ces] == [1, 2, 3]
    secs = {s["key"]: s for s in ces[0]["sections"]}
    flagged = [s for s in secs.values() if s["review"]]
    assert flagged, "mock drafts have blanks, so some section must need review"
    for s in flagged:
        assert s["reasons"] and len(s["reasons"]) <= 3
        assert not (any(r.startswith("Missing:") for r in s["reasons"]) and any("unfilled blank" in r for r in s["reasons"]))
    assert secs["nature_of_work"]["figures"][0][0] == 1 and "CAD screenshot" in secs["nature_of_work"]["figures"][0][1]
    nums = [no for s in ces[0]["sections"] for no, _ in s["paras"]]
    assert nums == list(range(1, len(nums) + 1))


def test_downloads_are_real_word_files(cid):
    d = Document(io.BytesIO(data.docx_bytes(cid, 1)))
    assert "Career Episode 1" in [p.text for p in d.paragraphs]
    assert any("CAD screenshot" in p.text for p in d.paragraphs), "figure alt text must be visible in the docx"
    assert any(p.text.startswith("REVIEW REQUIRED") for p in d.paragraphs)
    z = zipfile.ZipFile(io.BytesIO(data.zip_bytes(cid)))
    assert sorted(z.namelist()) == ["CE1.docx", "CE2.docx", "CE3.docx"]


def test_empty_client_has_no_reports(env):
    assert data.load(db.create_case("TS-0002")) == []


def test_overview_counts_reports_per_client_code(cid):
    other = db.create_case("PS-0011")
    rows = {r["code"]: r for r in data.overview()}
    assert rows["DEMO-0001"]["drafts"] == 3 and rows["DEMO-0001"]["review"] > 0 and rows["DEMO-0001"]["figures"] >= 1
    assert rows["PS-0011"]["drafts"] == 0 and rows["PS-0011"]["id"] == other
    assert [r["code"] for r in data.overview("0011")] == ["PS-0011"]
    assert [r["code"] for r in data.overview("demo 0001")] == ["DEMO-0001"]


# ---------- screens ----------

def test_no_gemini_or_live_text_anywhere(cid):
    text = page(app()).lower()
    assert "gemini" not in text and "live" not in text and "offline" not in text


def test_two_tabs_home_and_client_reports(cid):
    at = app()
    assert [t.label for t in at.tabs[:2]] == ["Home", "Client reports"]
    assert "Make a new CE report" in page(at)


def test_client_reports_tab_lists_and_searches_by_code(env):
    db.create_case("PS-0011"), db.create_case("AD-0556")
    at = app()
    assert "PS-0011" in page(at) and "AD-0556" in page(at)
    at.text_input(key="find").set_value("0011")
    at.run()
    assert not at.exception
    listing = [m.value for m in at.markdown if "class=\"list\"" in m.value or "class='row" in m.value][0]
    assert "PS-0011" in listing and "AD-0556" not in listing
    at.text_input(key="find").set_value("zzz")
    at.run()
    assert "No client matches." in page(at)


def test_opening_a_client_shows_review_marks_figures_and_code_named_downloads(cid):
    at = app()
    assert "Review required" not in page(at), "nothing opens until a client is chosen"
    at.selectbox(key="open").select(cid)
    at.run()
    assert not at.exception
    p = page(at)
    assert "Review required" in p and "Figure 1" in p and "CAD screenshot" in p
    assert {"Download all (.zip)", "Download CE 1 (.docx)"} <= {b.label for b in at.get("download_button")}
    assert len(at.tabs) == 5  # Home, Client reports, CE 1, CE 2, CE 3


def test_client_text_is_escaped(cid):
    outline.save_text(cid, 2, "intro", "Hello <script>alert(1)</script> world")
    at = app()
    at.selectbox(key="open").select(cid)
    at.run()
    p = page(at)
    assert "<script>alert(1)</script>" not in p and "&lt;script&gt;" in p


def test_home_refuses_a_name_and_pressing_generate_starts_nothing(env):
    at = app()
    at.text_input(key="code_0").set_value("Fresh Client")
    at.run()
    assert "Do not type the client" in page(at)
    assert not button(at, "Generate three drafts").disabled, "never disabled: a text box only updates when it loses focus"
    button(at, "Generate three drafts").click()
    at.run()
    assert "Nothing was started" in page(at) and "Still needed" in page(at)


def test_home_generate_needs_files_confirmation_and_who(env):
    at = app()
    at.text_input(key="code_0").set_value("fc 0001")  # normalized to FC-0001
    at.run()
    assert "New client" in page(at) and "Still needed" in page(at)  # no documents yet
    button(at, "Generate three drafts").click()
    at.run()
    assert "Nothing was started" in page(at) and "a transcript" in page(at)
    assert data.by_code("FC-0001") is None, "a client is only created when drafts are generated"


def test_home_generate_for_an_existing_client_writes_drafts_and_opens_them(env):
    c = extract.create_demo_case()  # code DEMO-0001, documents already saved
    at = app()
    at.text_input(key="code_0").set_value("demo 0001")
    at.run()
    assert "Existing client" in page(at) and "Saved: transcript.docx" in page(at)
    assert "the confirmation" in page(at) and "who confirmed it" in page(at)
    at.checkbox(key="own_0").check()
    at.text_area(key="details_0").set_value("Role: Student designer\nSteps: I sized the test rig")
    at.text_input(key="who_0").set_value("DEMO-0001")
    at.run()
    button(at, "Generate three drafts").click()
    at.run()
    assert not at.exception
    p = page(at)
    assert "2 of 3 drafts written for DEMO-0001" in p and p.count("Only 2 real project") == 1
    assert at.session_state["open"] == c  # the Client reports tab points at this client
    assert at.session_state["form_n"] == 0, "not all 3 written: the form stays so details can be added"
    assert "Review required" in p and "Download CE 1 (.docx)" in p
    assert "Download CE 3 (.docx)" not in p, "CE 3 has no real project, so it is skipped, never padded"


def test_generate_end_to_end_on_demo_case(env):
    """The demo client has only 2 real projects, so CE 3 must be skipped with a plain message, never padded."""
    c = extract.create_demo_case()
    res = data.generate(c, "Role: Student designer\nSteps: I designed the grip and ran the tensile test", "Test Client One")
    ok = [n for n, r in res.items() if r.get("ok")]
    assert ok == [1, 2], res
    assert "Only 2 real project" in res[3]["skipped"]
    ces = data.load(c)
    assert [x["no"] for x in ces] == ok
    assert any(s["figures"] for x in ces for s in x["sections"]), "drafts must carry at least one figure slot"
    assert data.zip_bytes(c)


def test_generate_needs_the_confirming_name(env):
    c = extract.create_demo_case()
    with pytest.raises(ValueError):
        data.generate(c, "", "")


def test_outcome_groups_equal_reasons_and_lists_written():
    res = {1: {"ok": True}, 2: {"ok": False, "skipped": "Only 1 real project was found."},
           3: {"ok": False, "skipped": "Only 1 real project was found."}}
    assert data.outcome(res) == ([1], [([2, 3], "Only 1 real project was found.")])
    assert data.outcome({1: {"ok": False, "error": "x"}, 2: {"ok": False}}) == (
        [], [([1], "x"), ([2], "This draft was not written.")])


def test_progress_labels_map_to_steps_and_unknown_labels_are_ignored():
    got = [data.step_of(x) for x in ("Reading documents", "Finding the client's projects",
                                      "Choosing the three best matches", "Reading the facts for Career Episode 2",
                                      "Drafting Career Episode 2 of 3", "Saving the draft", "Done", "???")]
    assert got == [0, 1, 2, 3, 4, 4, 5, None] and len(data.STEPS) == 5


def test_empty_details_do_not_wipe_saved_details(env):
    c = extract.create_demo_case()
    db.set_notes(c, "CE 3 is the dairy plant project.")
    data.generate(c, "", "DEMO-0001")
    assert db.get_case(c)["notes"] == "CE 3 is the dairy plant project."


def test_result_card_says_which_drafts_only_have_a_transcript_subject(env):
    at = app()
    at.session_state["home_result"] = ("DEMO-0001", [1, 2], [], [2])
    at.run()
    p = page(at)
    assert "Needs facts" in p and "CE 2" in p and "real steps, numbers and results" in p


def test_pressing_generate_right_after_typing_the_last_box_starts_the_run(env):
    """The code and the confirming name are typed last, with no click elsewhere: both arrive together with the click."""
    c = extract.create_demo_case()
    at = app()
    at.text_area(key="details_0").set_value("Role: Student designer\nSteps: I sized the test rig")
    at.checkbox(key="own_0").check()
    at.text_input(key="code_0").set_value("demo 0001")
    at.text_input(key="who_0").set_value("DEMO-0001")
    button(at, "Generate three drafts").click()
    at.run()
    assert not at.exception and "drafts written for DEMO-0001" in page(at) and at.session_state["open"] == c
