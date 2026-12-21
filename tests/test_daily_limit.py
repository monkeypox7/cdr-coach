"""The daily Gemini cap: no paid call starts once today's spending (at the .env prices) plus what is running reaches it.
A fake client stands in for Gemini, so nothing is spent."""
import types

import pytest

from core import db, extract, llm, pipeline


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.setenv("LLM_MOCK", "")
    monkeypatch.setenv("DAILY_LIMIT_USD", "5")
    for t in ("CHEAP", "MID", "STRONG"):  # the built-in prices, whatever the real .env says
        monkeypatch.delenv(f"PRICE_{t}_IN", raising=False)
        monkeypatch.delenv(f"PRICE_{t}_OUT", raising=False)
    monkeypatch.setattr(llm, "_inflight", 0.0)
    db.init_db()


class FakeClient:
    def __init__(self):
        self.calls = 0
        self.models = self

    def generate_content(self, **kw):
        self.calls += 1
        um = types.SimpleNamespace(prompt_token_count=1000, candidates_token_count=500, thoughts_token_count=0,
                                   cached_content_token_count=0)
        return types.SimpleNamespace(usage_metadata=um, text='{"ok": true}')


@pytest.fixture
def client(env, monkeypatch):
    fake = FakeClient()
    monkeypatch.setattr(llm, "_get_client", lambda: fake)
    return fake


def spend(usd, model=None):
    """Log `usd` of mid-tier spending now (mid prices 1.50 in / 7.50 out per 1M tokens: 1M in tokens = $1.50)."""
    db.usage_add(None, "draft", model or llm.models()["mid"], int(usd / 1.5 * 1_000_000), 0)


def test_spending_is_counted_at_the_prices_and_only_for_today(env):
    assert llm.spent_today() == 0
    spend(1.5)
    assert llm.spent_today() == pytest.approx(1.5)
    with db.conn() as c:  # a call from an earlier day
        c.execute("INSERT INTO usage(case_id,step,model,in_tokens,out_tokens,at) VALUES(NULL,'draft',?,?,0,?)",
                  (llm.models()["mid"], 10_000_000, "2000-01-01 10:00:00"))
    assert llm.spent_today() == pytest.approx(1.5)


def test_an_unknown_model_counts_at_the_strong_price(env):
    db.usage_add(None, "draft", "some-other-model", 1_000_000, 0)
    assert llm.spent_today() == pytest.approx(4.0)


def test_env_prices_win_over_the_built_in_ones(env, monkeypatch):
    monkeypatch.setenv("PRICE_MID_IN", "3.0")
    monkeypatch.setenv("PRICE_MID_OUT", "9.0")
    db.usage_add(None, "draft", llm.models()["mid"], 1_000_000, 1_000_000)
    assert llm.spent_today() == pytest.approx(12.0)


def test_over_the_cap_no_call_is_made(client):
    spend(5.0)
    with pytest.raises(llm.DailyLimit, match=r"daily Gemini limit of \$5.00 is reached"):
        llm.call("draft", "hello", schema={"type": "object"})
    assert client.calls == 0


def test_a_call_that_could_pass_the_cap_does_not_start(client):
    spend(4.9)  # a mid call usually costs up to 0.15: 4.9 + 0.15 is over 5
    with pytest.raises(llm.DailyLimit):
        llm.call("draft", "hello", schema={"type": "object"})
    assert client.calls == 0
    llm.call("extract_cv", "hello", schema={"type": "object"})  # a cheap call (0.02) still fits
    assert client.calls == 1


def test_under_the_cap_the_call_runs_is_logged_and_its_hold_is_released(client):
    assert llm.call("draft", "hello", schema={"type": "object"}) == {"ok": True}
    assert client.calls == 1 and llm._inflight == 0
    assert llm.spent_today() == pytest.approx((1000 * 1.5 + 500 * 7.5) / 1e6)


def test_the_hold_is_released_when_the_call_fails(env, monkeypatch):
    class Broken(FakeClient):
        def generate_content(self, **kw):
            raise RuntimeError("overloaded")
    monkeypatch.setattr(llm, "_get_client", lambda: Broken())
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError, match="failed"):
        llm.call("draft", "hello", schema={"type": "object"})
    assert llm._inflight == 0


def test_calls_running_side_by_side_are_counted_against_the_cap(client):
    spend(4.75)
    llm._inflight = 0.15  # one mid call is running
    with pytest.raises(llm.DailyLimit):
        llm.call("draft", "hello", schema={"type": "object"})


def test_the_cap_can_be_raised_and_switched_off_but_a_typo_keeps_it(env, monkeypatch):
    assert llm.daily_limit() == 5
    monkeypatch.setenv("DAILY_LIMIT_USD", "12.5")
    assert llm.daily_limit() == 12.5
    monkeypatch.setenv("DAILY_LIMIT_USD", "off")
    assert llm.daily_limit() is None
    monkeypatch.setenv("DAILY_LIMIT_USD", "five dollars")
    assert llm.daily_limit() == 5


def test_offline_mock_mode_is_never_capped(env, monkeypatch):
    spend(50)
    monkeypatch.setenv("LLM_MOCK", "1")
    assert llm.call("draft", "hello", mock={"x": 1}) == {"x": 1}
    llm.check_budget()  # nothing to spend, so nothing to stop
    assert llm.budget_text() == ""


def test_the_screen_text_shows_spend_and_cap(env):
    spend(1.5)
    assert llm.budget_text() == "$1.50 of $5.00 today"


def test_a_run_started_over_the_cap_stops_at_once_with_the_plain_message(env):
    cid = extract.create_demo_case()
    spend(5.0)
    with pytest.raises(ValueError, match="daily Gemini limit"):
        pipeline.generate_all(cid, "Role: student designer", "Test Lead")
