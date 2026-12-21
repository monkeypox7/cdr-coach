"""generate_all must not destroy what the applicant changed, and a Cancel must not be followed by new drafts.
Offline mock mode, temp DB, fake client only."""
import threading

import pytest

from core import db, draft, extract, llm, outline, pipeline, projects, rules

DETAILS = """Role: Student designer
Tools and software: CAD software; FEA software
Standards: IS 1608; ISO 6892-1
Solo or team: solo
Organisation: Sample Institute of Technology
Steps: Designed the grip; Ran the analysis
Results: Stress stayed below yield
Problems: Mesh failed near an edge"""
MINE = "My own words about the project."


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()
    c = extract.create_demo_case()
    for i in range(1, 4):
        projects.add_manual_candidate(c, f"Client described project {i}", "told by client", "client said so", "academic")
    return c


def _model_writes_new_text(monkeypatch, text="Second run {}."):
    """From now on the drafting step returns different text, so a rewrite can be told from a repeat."""
    real = llm.call

    def fake(step, *a, **k):
        if step == "draft":
            return {"sections": {key: text.format(key) for key in k["schema"]["properties"]["sections"]["required"]}}
        return real(step, *a, **k)

    monkeypatch.setattr(llm, "call", fake)


def test_regenerate_keeps_a_section_the_applicant_changed(cid, monkeypatch):
    first = pipeline.generate_all(cid, DETAILS, "Test Lead")
    assert all(r["ok"] for r in first.values())
    outline.save_text(cid, 1, "intro", MINE)  # the applicant's own words
    draft.mark_reviewed(cid, 1, "intro", "Applicant")
    _model_writes_new_text(monkeypatch)
    res = pipeline.generate_all(cid, DETAILS, "Test Lead")
    assert outline.load_text(cid, 1, "intro") == MINE
    assert "intro" in draft.sections_reviewed(cid, 1)  # the tick still holds: the text did not change
    assert "Second run pea." in outline.load_text(cid, 1, "pea")  # sections nobody touched are still rewritten
    assert "Second run intro." in outline.load_text(cid, 2, "intro")
    assert res[1]["kept_edited"] == ["intro"] and res[2]["kept_edited"] == res[3]["kept_edited"] == []


def test_keep_edits_false_replaces_everything_as_before(cid, monkeypatch):
    pipeline.generate_all(cid, DETAILS, "Test Lead")
    outline.save_text(cid, 1, "intro", MINE)
    _model_writes_new_text(monkeypatch)
    res = pipeline.generate_all(cid, DETAILS, "Test Lead", keep_edits=False)
    assert "Second run intro." in outline.load_text(cid, 1, "intro") and res[1]["kept_edited"] == []


def test_draft_ce_requires_explicit_intent_to_replace_applicant_edits(cid):
    pipeline.generate_all(cid, DETAILS, "Test Lead")
    outline.save_text(cid, 1, "intro", MINE)
    draft.draft_ce(cid, 1, overwrite=True)
    assert outline.load_text(cid, 1, "intro") == MINE
    draft.draft_ce(cid, 1, overwrite=True, keep_edited=False)
    assert outline.load_text(cid, 1, "intro") != MINE


def test_drafts_without_a_record_are_kept_until_replacement_is_confirmed(cid, monkeypatch):
    pipeline.generate_all(cid, DETAILS, "Test Lead")
    db.kv_set(cid, "drafted:1", {})  # a draft from before the app kept a record of what it wrote
    with_text = [k for k in rules.KEYS if outline.load_text(cid, 1, k).strip()]
    assert draft.untracked(cid, 1) == with_text and draft.untracked(cid, 2) == []
    outline.save_text(cid, 1, "intro", MINE)
    old = {k: outline.load_text(cid, 1, k) for k in rules.KEYS}
    _model_writes_new_text(monkeypatch)
    res = pipeline.generate_all(cid, DETAILS, "Test Lead")
    assert {k: outline.load_text(cid, 1, k) for k in with_text} == {k: old[k] for k in with_text}
    assert res[1]["kept_untracked"] == with_text and res[2]["kept_untracked"] == []
    assert "Second run intro." in outline.load_text(cid, 2, "intro")  # the tracked CEs are rewritten as before
    pipeline.generate_all(cid, DETAILS, "Test Lead", replace_untracked=True)  # the explicit confirmation
    assert "Second run intro." in outline.load_text(cid, 1, "intro") and draft.untracked(cid, 1) == []


def test_a_partial_redraft_does_not_make_untouched_sections_look_edited(cid, monkeypatch):
    pipeline.generate_all(cid, DETAILS, "Test Lead")
    outline.save_text(cid, 1, "creative", "")  # a blank section is written again, the others are kept
    draft.draft_ce(cid, 1)
    _model_writes_new_text(monkeypatch)
    res = pipeline.generate_all(cid, DETAILS, "Test Lead")
    assert all(r["kept_edited"] == [] for r in res.values())


def test_cancel_is_not_followed_by_new_drafts(cid, monkeypatch):
    pipeline.generate_all(cid, DETAILS, "Test Lead")
    before = {(n, k): outline.load_text(cid, n, k) for n in (1, 2, 3) for k in rules.KEYS}
    _model_writes_new_text(monkeypatch)
    real, release = llm.call, threading.Event()

    def held(step, *a, **k):  # every drafting call waits until the Cancel has been raised
        if step == "draft":
            release.wait(5)
        return real(step, *a, **k)

    monkeypatch.setattr(llm, "call", held)

    class Cancel(BaseException):
        pass

    def progress(label, frac=0.0):
        if label.startswith(("Reading the facts", "Drafting")):  # the first label from a worker: Cancel is pressed now
            threading.Timer(0.5, release.set).start()  # the held drafts are freed only after the cancel took effect
            raise Cancel()

    with pytest.raises(Cancel):
        pipeline.generate_all(cid, DETAILS, "Test Lead", on_progress=progress)
    after = {(n, k): outline.load_text(cid, n, k) for n in (1, 2, 3) for k in rules.KEYS}
    assert after == before
