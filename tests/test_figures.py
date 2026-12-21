"""Client's own pictures in figure slots: matched by evidence only, never made. Synthetic fake client only."""
import io
import os

import pytest
from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from PIL import Image

from types import SimpleNamespace

from core import db, draft, export, facts, figures, llm, outline, projects

SLOT = "[FIGURE 1: Stress plot of the grip from my analysis. Source: grip_report.docx]"


def png(size=100):
    """A picture too noisy to shrink, so it is above MIN_BYTES."""
    buf = io.BytesIO()
    Image.frombytes("RGB", (size, size), os.urandom(size * size * 3)).save(buf, "PNG")
    return buf.getvalue()


def docx_with_picture(caption, before="Some text about the work."):
    doc = Document()
    doc.add_paragraph(before)
    doc.add_picture(io.BytesIO(png()))
    doc.add_paragraph(caption)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def add_project_file(cid, name, data, ce=1):
    """A client file that is evidence of the project of CE `ce` ALONE: only such a file is placed by itself."""
    f = db.add_file(cid, "project", name, data)
    plist, pid = projects.load(cid), projects.for_ce(cid, ce)["id"]
    for p in plist:
        if p["id"] == pid:
            p["evidence"] = [*p.get("evidence", []), {"file_id": f["id"], "note": "test"}]
    db.kv_set(cid, "projects", plist)
    return f


def hold(cid, n, slot, name, score):
    """What a side-by-side run leaves in CE n: the client file `name` placed in slot `slot` with this score."""
    path = next(f["path"] for f in db.list_files(cid, "project") if f["filename"] == name)
    db.kv_set(cid, f"figures:{n}", {**(db.kv_get(cid, f"figures:{n}") or {}),
              slot: {"file": name, "path": path, "index": 0, "alt": "x", "score": score, "by": "text"}})


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()
    c = db.create_case("TS-0001")
    ids = [projects.add_manual_candidate(c, f"Fake project {i}", "told", "client said so", "academic")["id"]
           for i in (1, 2, 3)]
    projects.assign(c, {1: ids[0], 2: ids[1], 3: ids[2]})
    return c


def test_split_slot_and_pick_need_clear_evidence():
    assert figures.split_slot("Stress plot. Source: grip_report.docx") == ("Stress plot", "grip_report.docx")
    assert figures.split_slot("Only an alt text") == ("Only an alt text", "")
    imgs = [("a.docx", "Figure 1: Stress plot of the grip"), ("b.docx", "Figure 2: Mesh of the grip")]
    assert figures.pick("Stress plot of the grip", "", imgs) == 0
    assert figures.pick("Stress mesh of the grip", "", imgs) is None  # a tie is not clear
    assert figures.pick("Pump curve", "", imgs) is None  # nothing shared
    assert figures.pick("Grip", "", imgs) is None  # one shared word is weak ...
    assert figures.pick("Grip", "b.docx", imgs) is None  # ... and the file name never makes it enough
    assert figures.pick("Stress mesh of the grip", "b.docx", imgs) == 1  # the file name only breaks a tie
    flow = [("a.docx", "Figure 1: Flow chart of the pump")]
    assert figures.pick("Organisational chart of the pump", "a.docx", flow) is None  # chart is a kind of picture, not a subject
    assert figures.pick("Organisational chart", "", [("a.docx", "Figure 1: Organisational chart")]) is None


def test_scan_reads_uploads_word_files_and_pdfs(tmp_path):
    (tmp_path / "rig_photo.png").write_bytes(png())
    (tmp_path / "grip.docx").write_bytes(docx_with_picture("Figure 1: Stress plot of the grip"))
    Image.frombytes("RGB", (120, 120), os.urandom(120 * 120 * 3)).save(tmp_path / "scan.pdf", "PDF")
    (tmp_path / "broken.docx").write_bytes(b"not a word file")
    (tmp_path / "notes.txt").write_text("no pictures")
    up = figures._scan(tmp_path / "rig_photo.png")
    assert len(up) == 1 and "rig photo" in up[0][0] and up[0][1]()[1] == ".png"
    wd = figures._scan(tmp_path / "grip.docx")
    assert len(wd) == 1 and "Stress plot of the grip" in wd[0][0] and "Some text" in wd[0][0]
    assert figures._load(wd[0][1]) is not None
    pdf = figures._scan(tmp_path / "scan.pdf")
    assert len(pdf) == 1 and figures._load(pdf[0][1]) is not None
    assert figures._scan(tmp_path / "broken.docx") == [] and figures._scan(tmp_path / "notes.txt") == []


def test_scan_is_kept_until_the_file_changes(tmp_path):
    f = tmp_path / "grip.docx"
    f.write_bytes(docx_with_picture("Figure 1: Stress plot of the grip"))
    first = figures._scan(f)
    assert figures._scan(f) is first, "same file: not opened again"
    f.write_bytes(docx_with_picture("Figure 1: Mesh of the grip", before="Other text, a bit longer than before."))
    again = figures._scan(f)
    assert again is not first and "Mesh of the grip" in again[0][0], "changed file: read again"
    assert figures._scan(tmp_path / "gone.docx") == []  # a file that is not there gives no pictures, not an error


def test_small_pictures_are_not_figures(tmp_path):
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), "white").save(buf, "PNG")  # a logo-sized picture
    (tmp_path / "logo_stress_plot.png").write_bytes(buf.getvalue())
    assert figures._load(figures._scan(tmp_path / "logo_stress_plot.png")[0][1]) is None


def test_place_export_and_flags(cid):
    add_project_file(cid, "grip_report.docx", docx_with_picture("Figure 1: Stress plot of the grip"))
    add_project_file(cid, "unrelated.png", png())
    outline.save_text(cid, 1, "pea", f"I ran the analysis.\n\n{SLOT}\n\n"
                                     "[FIGURE 2: Pump curve. Source: the client's own file, to be chosen]")
    got = figures.place(cid, 1)
    assert list(got) == [1] and got[1]["file"] == "grip_report.docx" and got == figures.placements(cid, 1)
    assert figures.picture(got[1])[1] == ".png"
    ui = figures.placed(cid, 1)
    assert list(ui) == [1] and ui[1]["name"] == "grip_report.docx" and ui[1]["uri"].startswith("data:image/png;base64,")
    assert figures.picture({**got[1], "index": 9}) is None  # the file changed since: no crash, no picture
    path = export.export_ce(cid, 1)
    doc = Document(str(path))
    assert len(doc.inline_shapes) == 1  # the matched picture is in the Word file
    caption = [p.text for p in doc.paragraphs if "Source: grip_report.docx" in p.text]
    assert caption and "Stress plot of the grip from my analysis" in caption[0] and "[FIGURE 1" not in caption[0]
    slot = [r for p in doc.paragraphs for r in p.runs if r.text.startswith("[FIGURE 2:")]
    assert slot and slot[0].font.highlight_color == WD_COLOR_INDEX.YELLOW  # no match: the slot stays as it was
    reasons = [f["reason"] for f in draft.review_flags(cid, 1)["pea"]]
    assert any("Figure 2" in r for r in reasons) and not any("Figure 1" in r for r in reasons)


def test_draft_places_a_matching_upload(cid):
    add_project_file(cid, "organisational_position.png", png())  # the offline org chart slot asks for these two words
    facts.save_facts(cid, 1, {"fields": {"title": "Tensile test", "team": "solo", "role": "Student designer"}, "qa": []})
    facts.attest(cid, 1, "Test Client One")
    draft.draft_ce(cid, 1)
    assert figures.placements(cid, 1)[1]["file"] == "organisational_position.png"
    assert not any("Figure 1" in f["reason"] for f in draft.review_flags(cid, 1).get("org_chart", []))


ORG = "[FIGURE 1: Organisational chart of the design team. Source: the client's own file, to be chosen]"
PLOT = "[FIGURE 2: Stress plot of the grip. Source: the client's own file, to be chosen]"


def _two_pictures(cid):
    add_project_file(cid, "grip_report.docx", docx_with_picture("Figure 1: Stress plot of the grip jaw under tensile load"))
    add_project_file(cid, "team.docx", docx_with_picture("Figure 2: Organisational chart of the design team"))


def test_slot_and_blank_in_one_paragraph_still_gets_the_picture(cid):
    """A live draft writes the slot and a blank in ONE paragraph: the Word file must show the picture and the blank."""
    add_project_file(cid, "grip_report.docx", docx_with_picture("Figure 1: Stress plot of the grip"))
    outline.save_text(cid, 1, "pea", f"{SLOT}\n[MISSING: Your role; Solo or team]\n\n"
                                     f"Before the chart. {SLOT.replace('FIGURE 1', 'FIGURE 2')} After the chart.")
    figures.place(cid, 1)
    db.kv_set(cid, "figures:1", {**figures.placements(cid, 1), 2: figures.placements(cid, 1)[1]})  # slot 2 has one too
    doc = Document(str(export.export_ce(cid, 1)))
    assert len(doc.inline_shapes) == 2
    text = [p.text for p in doc.paragraphs]
    assert not any("[FIGURE" in t for t in text)  # both slots became pictures
    cap = [t for t in text if "Source: grip_report.docx" in t]
    assert cap[0].startswith("1. Figure 1:") and cap[1].startswith("Figure 2:")  # the number is written once per paragraph
    blank = [r for p in doc.paragraphs for r in p.runs if r.text == "[MISSING: Your role; Solo or team]"]
    assert blank and blank[0].font.highlight_color == WD_COLOR_INDEX.YELLOW
    assert "2. Before the chart." in text and "After the chart." in text


def test_one_open_slot_next_to_a_placed_one_stays_visible(cid):
    add_project_file(cid, "grip_report.docx", docx_with_picture("Figure 1: Stress plot of the grip"))
    outline.save_text(cid, 1, "pea", f"{SLOT} [FIGURE 2: Pump curve. Source: the client's own file, to be chosen]")
    figures.place(cid, 1)
    doc = Document(str(export.export_ce(cid, 1)))
    assert len(doc.inline_shapes) == 1
    open_slot = [r for p in doc.paragraphs for r in p.runs if r.text.startswith("[FIGURE 2:")]
    assert open_slot and open_slot[0].font.highlight_color == WD_COLOR_INDEX.YELLOW


def test_one_picture_stays_in_one_career_episode_the_best_match(cid):
    _two_pictures(cid)
    for n, score in ((1, 3), (2, 6), (3, 3)):  # as if each CE had matched the same picture on its own
        hold(cid, n, 2, "grip_report.docx", score)
    figures.settle(cid)
    held = {n: figures.placements(cid, n) for n in (1, 2, 3)}
    assert list(held[2]) == [2] and held[2][2]["file"] == "grip_report.docx"
    assert held[1] == {} and held[3] == {}  # the weaker matches leave an open slot, the flag shows it
    outline.save_text(cid, 1, "pea", PLOT)
    assert any("Figure 2" in f["reason"] for f in draft.review_flags(cid, 1)["pea"])
    outline.save_text(cid, 2, "pea", PLOT)
    assert len(Document(str(export.export_ce(cid, 1))).inline_shapes) == 0
    assert len(Document(str(export.export_ce(cid, 2))).inline_shapes) == 1


def test_a_tie_goes_to_the_lowest_episode_number(cid):
    _two_pictures(cid)
    for n in (1, 2, 3):
        hold(cid, n, 2, "grip_report.docx", 4)
    figures.settle(cid)
    assert list(figures.placements(cid, 1)) == [2]
    assert figures.placements(cid, 2) == {} and figures.placements(cid, 3) == {}


def test_two_different_pictures_each_stay_where_they_fit(cid):
    _two_pictures(cid)
    hold(cid, 1, 1, "team.docx", 5)
    hold(cid, 1, 2, "grip_report.docx", 3)
    hold(cid, 2, 2, "grip_report.docx", 6)
    figures.settle(cid)
    assert {k: v["file"] for k, v in figures.placements(cid, 1).items()} == {1: "team.docx"}  # chart stays, plot moved
    assert {k: v["file"] for k, v in figures.placements(cid, 2).items()} == {2: "grip_report.docx"}
    figures.settle(cid)  # running it again changes nothing
    assert list(figures.placements(cid, 1)) == [1] and list(figures.placements(cid, 2)) == [2]


def test_a_file_is_placed_only_in_the_episode_whose_project_it_proves(cid):
    """An unassigned file, a file of another project and a file shared by two projects are never placed by themselves."""
    add_project_file(cid, "grip_report.docx", docx_with_picture("Figure 1: Stress plot of the grip"), ce=1)
    unassigned = db.add_file(cid, "project", "loose_stress_plot.docx", docx_with_picture("Figure 1: Stress plot of the grip"))
    shared = add_project_file(cid, "both.docx", docx_with_picture("Figure 1: Stress plot of the grip"), ce=1)
    plist = projects.load(cid)
    for p in plist:
        if p["id"] == projects.for_ce(cid, 2)["id"]:
            p["evidence"] = [*p.get("evidence", []), {"file_id": shared["id"], "note": "test"}]
    db.kv_set(cid, "projects", plist)
    outline.save_text(cid, 1, "pea", PLOT)
    got = figures.place(cid, 1)
    assert got[2]["file"] == "grip_report.docx"  # the file that is evidence of project 1 alone
    for n in (2, 3):  # the other projects own none of the three files outright
        outline.save_text(cid, n, "pea", PLOT)
        assert figures.place(cid, n) == {} and unassigned["id"] not in {e.get("file_id") for e in projects.for_ce(cid, n)["evidence"]}
    add_project_file(cid, "grip_report2.docx", docx_with_picture("Figure 1: Stress plot of the grip"), ce=2)
    outline.save_text(cid, 1, "pea", PLOT)
    assert {v["file"] for v in figures.place(cid, 1).values()} == {"grip_report.docx"}  # never CE 2's file


# ---- the model looks at the pictures (live mode only); every call here is mocked ----
TEAM = ("[FIGURE 1: Organisational chart showing the project team structure and my position. "
        "Source: team_report.docx]")


def marked_png(size=100):
    """Noise with a pure red corner: the fake model finds the 'organisational chart' by it."""
    img = Image.frombytes("RGB", (size, size), os.urandom(size * size * 3))
    img.paste((255, 0, 0), (0, 0, 20, 20))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def ten_pictures(chart_at=4):
    """A Word file with 10 pictures and no caption that says what any of them is; the first one is wide."""
    doc = Document()
    blobs = {}
    for i in range(10):
        doc.add_paragraph(f"Item {i}.")
        blobs[i] = marked_png() if i == chart_at else png(100)
        if i == 0:  # wider than the 512 px the model gets
            buf = io.BytesIO()
            Image.frombytes("RGB", (1000, 200), os.urandom(1000 * 200 * 3)).save(buf, "PNG")
            blobs[i] = buf.getvalue()
        doc.add_picture(io.BytesIO(blobs[i]))
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue(), blobs


class Model:
    """Stands in for llm.call in live mode. answer=None: says the number of the picture with the red corner."""

    def __init__(self, answer=None, error=None):
        self.answer, self.error, self.calls = answer, error, []

    def __call__(self, step, prompt, **kw):
        self.calls.append((step, prompt, kw))
        if self.error:
            raise self.error
        if self.answer is not None:
            return {"picture": self.answer}
        for i, (data, _mime) in enumerate(kw["files"], 1):
            if Image.open(io.BytesIO(data)).convert("RGB").getpixel((2, 2)) == (255, 0, 0):
                return {"picture": i}
        return {"picture": 0}


def live(monkeypatch, model=None):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.setenv("LLM_MOCK", "")
    if model:
        monkeypatch.setattr(llm, "call", model)
    return model


@pytest.fixture
def team(cid):
    data, blobs = ten_pictures()
    add_project_file(cid, "team_report.docx", data)
    outline.save_text(cid, 1, "org_chart", TEAM)
    return cid, blobs


def test_a_generic_word_plus_the_file_name_places_nothing(cid, monkeypatch):
    """The reported bug: 'chart' in the text near another picture + the file name used to reach the score of 2."""
    monkeypatch.setattr(llm, "call", lambda *a, **k: pytest.fail("mock mode must not call the model"))
    add_project_file(cid, "pump_report.docx", docx_with_picture("Figure 1: Flow chart of the pump test"))
    outline.save_text(cid, 1, "pea", "[FIGURE 1: Organisational chart of the project team. Source: pump_report.docx]")
    assert figures.place(cid, 1) == {} and figures.placements(cid, 1) == {}


def test_two_real_shared_words_still_place_in_mock_mode(cid, monkeypatch):
    monkeypatch.setattr(llm, "call", lambda *a, **k: pytest.fail("mock mode must not call the model"))
    add_project_file(cid, "grip_report.docx", docx_with_picture("Figure 1: Stress plot of the grip"))
    outline.save_text(cid, 1, "pea", SLOT)
    got = figures.place(cid, 1)
    assert got[1]["file"] == "grip_report.docx" and got[1]["by"] == "text"
    assert {"file", "path", "index", "alt", "score"} <= set(got[1])  # the saved shape only grew


def test_the_model_picks_the_org_chart_out_of_ten_pictures(team, monkeypatch):
    cid, blobs = team
    model = live(monkeypatch, Model())
    got = figures.place(cid, 1)
    assert list(got) == [1] and got[1]["file"] == "team_report.docx" and got[1]["index"] == 4 and got[1]["by"] == "vision"
    assert figures.picture(got[1])[0] == blobs[4]  # the client's own bytes, never redrawn or resized
    step, prompt, kw = model.calls[0]
    assert len(model.calls) == 1 and step == "figure_pick" and kw["tier"] == "cheap" and len(kw["files"]) == 8
    assert "Organisational chart showing the project team structure" in prompt and "0" in prompt
    assert all(max(Image.open(io.BytesIO(d)).size) <= figures.MAX_SIDE for d, _ in kw["files"])  # downscaled
    assert all(m == "image/png" for _, m in kw["files"])


@pytest.mark.parametrize("answer", [0, 99, -1, "3", None, True])
def test_none_or_an_unusable_answer_places_nothing(team, monkeypatch, answer):
    cid, _ = team
    live(monkeypatch, lambda *a, **k: {"picture": answer})
    assert figures.place(cid, 1) == {} and figures.placements(cid, 1) == {}


def test_a_model_error_places_nothing_and_does_not_break_the_draft(team, monkeypatch):
    cid, _ = team
    outline.save_text(cid, 1, "pea", TEAM + "\n\n" + TEAM.replace("FIGURE 1", "FIGURE 2"))
    model = live(monkeypatch, Model(error=RuntimeError("timeout")))
    assert figures.place(cid, 1) == {}
    assert len(model.calls) == 1  # after one failure the draft does not ask again for its other slot


def test_the_verdict_is_reused_while_nothing_changes(team, monkeypatch):
    cid, _ = team
    model = live(monkeypatch, Model())
    first = figures.place(cid, 1)
    assert figures.place(cid, 1) == first and len(model.calls) == 1  # same slot, same pictures: no second call
    outline.save_text(cid, 1, "org_chart", TEAM.replace("my position", "my place in the team"))
    figures.place(cid, 1)
    assert len(model.calls) == 2  # a new slot text is a new question


def test_a_none_verdict_is_reused_too(team, monkeypatch):
    cid, _ = team
    model = live(monkeypatch, Model(answer=0))
    assert figures.place(cid, 1) == {} and figures.place(cid, 1) == {} and len(model.calls) == 1


def test_an_offline_draft_keeps_the_saved_verdict(team, monkeypatch):
    cid, _ = team
    model = live(monkeypatch, Model())
    figures.place(cid, 1)
    monkeypatch.setenv("LLM_MOCK", "1")
    assert figures.place(cid, 1) == {}  # offline: the strict text rule only, no model call
    monkeypatch.setenv("LLM_MOCK", "")
    assert list(figures.place(cid, 1)) == [1] and len(model.calls) == 1  # back online: the saved verdict still holds


def test_the_live_call_uses_the_cheap_model_and_is_metered(team, monkeypatch):
    cid, _ = team
    live(monkeypatch)
    seen = {}

    def generate_content(**kw):
        seen.update(kw)
        usage = SimpleNamespace(prompt_token_count=900, candidates_token_count=3, thoughts_token_count=0,
                                cached_content_token_count=0)
        return SimpleNamespace(usage_metadata=usage, text='{"picture": 5}')

    monkeypatch.setattr(llm, "_get_client", lambda: SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
    assert figures.place(cid, 1)[1]["index"] == 4
    assert seen["model"] == llm.models()["cheap"] and len(seen["contents"]) == 9  # 8 pictures + the question
    assert seen["contents"][0].inline_data.mime_type == "image/png"
    row = [r for r in db.usage_summary(cid) if r["step"] == "figure_pick"][0]
    assert (row["calls"], row["in_t"]) == (1, 900)


def test_small_pictures_and_pictures_the_model_cannot_use_are_not_sent(cid, monkeypatch):
    model = live(monkeypatch, Model(answer=1))
    tiny = io.BytesIO()
    Image.new("RGB", (20, 20), "white").save(tiny, "PNG")
    doc = Document()
    doc.add_picture(io.BytesIO(tiny.getvalue()))  # a logo
    doc.add_picture(io.BytesIO(png()))
    buf = io.BytesIO()
    doc.save(buf)
    add_project_file(cid, "team_report.docx", buf.getvalue())
    outline.save_text(cid, 1, "org_chart", TEAM)
    got = figures.place(cid, 1)
    assert len(model.calls[0][2]["files"]) == 1 and got[1]["index"] == 1  # the logo was never offered
    assert figures._small(b"not a picture", ".gif") == (b"not a picture", "image/gif")  # no resize possible: the original
