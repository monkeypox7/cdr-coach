"""Token savers: the cached-token meter and 'same input, no second LLM call'. Temp DB, synthetic fake client only."""
import sqlite3
from types import SimpleNamespace

import pytest

from core import db, extract, facts_fill, llm, pipeline, projects


@pytest.fixture
def cid(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("LLM_MOCK", "1")
    db.init_db()
    return extract.create_demo_case()


def counter(monkeypatch):
    """{step: number of llm.call calls}; the real (mock-mode) call still runs."""
    seen, real = {}, llm.call

    def fake(step, prompt, **kw):
        seen[step] = seen.get(step, 0) + 1
        return real(step, prompt, **kw)

    monkeypatch.setattr(llm, "call", fake)
    return seen


def test_fingerprint_changes_with_input_and_with_live_mode(monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "1")
    mock = llm.fingerprint("a", b"x")
    assert mock == llm.fingerprint("a", b"x") and mock != llm.fingerprint("b", b"x") != llm.fingerprint("a", b"y")
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.setenv("LLM_MOCK", "")
    assert llm.fingerprint("a", b"x") != mock  # an answer made offline must never block a live run


def test_projects_are_not_asked_again_for_the_same_material(cid, monkeypatch):
    seen = counter(monkeypatch)
    first = projects.find_candidates(cid)
    assert projects.find_candidates(cid) == first and seen["projects"] == 1
    db.set_notes(cid, "The client also built a fixture.")  # new material: ask again
    projects.find_candidates(cid)
    assert seen["projects"] == 2


def test_facts_are_not_asked_again_for_the_same_material(cid, monkeypatch):
    for i in range(1, 4):
        projects.add_manual_candidate(cid, f"Client described project {i}", "told", "client said so", "academic")
    pipeline.analyze(cid, ask=False)
    seen = counter(monkeypatch)
    facts_fill.fill_facts(cid, 1, "Tools: a drill")
    again = facts_fill.fill_facts(cid, 1, "Tools: a drill")
    assert seen["facts"] == 1 and again["filled"] == [] and again["still_missing"]
    facts_fill.fill_facts(cid, 1, "Tools: a drill\nRole: designer")
    assert seen["facts"] == 2


def test_cached_tokens_are_saved_and_summed(cid):
    db.usage_add(cid, "draft", "m", 100, 20, 60)
    db.usage_add(cid, "draft", "m", 50, 5)
    row = db.usage_summary(cid)[0]
    assert (row["in_t"], row["out_t"], row["cached_t"]) == (150, 25, 60)


def test_old_database_without_the_cached_column_is_upgraded(tmp_path, monkeypatch):
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as c:
        c.execute("CREATE TABLE usage(id INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT, step TEXT, model TEXT, "
                  "in_tokens INTEGER, out_tokens INTEGER, at TEXT)")
        c.execute("INSERT INTO usage(case_id,step,model,in_tokens,out_tokens,at) VALUES('c','draft','m',10,2,'t')")
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", path)
    db.init_db()
    db.init_db()  # running it twice is harmless
    db.usage_add("c", "draft", "m", 5, 1, 4)
    assert db.usage_summary("c")[0]["cached_t"] == 4


def test_live_call_records_cached_tokens(cid, monkeypatch):
    usage = SimpleNamespace(prompt_token_count=100, candidates_token_count=10, thoughts_token_count=0,
                            cached_content_token_count=80)
    client = SimpleNamespace(models=SimpleNamespace(
        generate_content=lambda **kw: SimpleNamespace(usage_metadata=usage, text="ok")))
    monkeypatch.setattr(llm, "_get_client", lambda: client)
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.setenv("LLM_MOCK", "")
    assert llm.call("draft", "hi", case_id=cid) == "ok"
    row = db.usage_summary(cid)[0]
    assert (row["in_t"], row["cached_t"]) == (100, 80)
    assert "80 cached" in llm.usage_text(cid)
