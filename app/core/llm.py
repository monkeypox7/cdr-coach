"""Gemini wrapper: tier routing by complexity, JSON output, token meter, offline mock mode.

Usage:
    from core import llm
    out = llm.call("extract_cv", prompt, schema=SCHEMA_DICT, files=[(bytes, "application/pdf")],
                   case_id=cid, mock={"cv": {}})
`schema` is a JSON-schema dict -> returns parsed JSON. No schema -> returns text.
If there is no GEMINI_API_KEY (or LLM_MOCK=1) the `mock` value is returned instead (callable ok), so the UI
can be built and tested without spending anything. No mock given -> raises LLMUnavailable.
"""
import hashlib
import json
import os
import re
import threading
import time

from dotenv import load_dotenv

from . import db, shrink

load_dotenv(db.ROOT / ".env")


class LLMUnavailable(RuntimeError):
    pass


class DailyLimit(RuntimeError):
    """Today's Gemini spending cap is reached. The message is plain and safe to show."""


# Daily cap (DAILY_LIMIT_USD in .env, default 5, "off" removes it). No paid call STARTS if the money already spent today,
# plus what the calls still running may cost, plus this call's usual cost would pass the cap. One call that turns out
# bigger than usual can overshoot by a few cents. The day is the server's calendar day.
_PRICES = {"cheap": (0.30, 2.50), "mid": (1.50, 7.50), "strong": (4.00, 20.00)}  # USD per 1M tokens in/out if .env has none
_ALLOW = {"cheap": 0.02, "mid": 0.15, "strong": 0.50}  # what one call of a tier usually costs at most
_budget_lock = threading.Lock()
_inflight = 0.0


def daily_limit():
    v = os.getenv("DAILY_LIMIT_USD", "5").strip().lower()
    if v in ("off", "none", "no"):
        return None
    try:
        return max(0.0, float(v))
    except ValueError:
        return 5.0  # a typo must never remove the cap


# Step -> base tier. cheap = extraction/ranking, mid = questions/outline/feedback, strong = final review only.
STEP_TIER = {
    "extract_transcript": "cheap", "extract_cv": "cheap", "extract_letter": "cheap",
    "source_rank": "cheap", "projects": "mid", "questions": "mid", "outline": "mid",
    "feedback": "mid", "draft": "mid", "reasoning": "mid", "final_review": "strong",
}


def models():
    return {
        "cheap": os.getenv("GEMINI_MODEL_CHEAP", "gemini-3.5-flash-lite"),
        "mid": os.getenv("GEMINI_MODEL_MID", "gemini-3.8-flash"),
        "strong": os.getenv("GEMINI_MODEL_STRONG", "gemini-4-carbon"),
    }


def is_live():
    return bool(os.getenv("GEMINI_API_KEY")) and os.getenv("LLM_MOCK", "") not in ("1", "true", "yes")


def fingerprint(*parts):
    """Hash of everything that decides an answer (parts: model names, prompts, file bytes) plus live-or-mock mode.
    The same hash means the same question, so a step can skip a second paid call and keep its saved result."""
    h = hashlib.sha256(str(is_live()).encode())
    for p in parts:
        h.update(p if isinstance(p, bytes) else str(p).encode("utf-8"))
        h.update(b"\0")
    return h.hexdigest()


def pick_tier(step, n_chars=0, n_files=0):
    """Complexity routing: start from the step's tier, escalate cheap->mid for big inputs."""
    tier = STEP_TIER.get(step, "mid")
    if tier == "cheap" and (n_chars > 40_000 or n_files > 6):
        tier = "mid"
    return tier


_client = None


def _get_client():
    global _client
    if _client is None:
        from google import genai
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return _client


def list_models():
    """Model names the key can use (for the Home page 'Check models' button)."""
    if not is_live():
        raise LLMUnavailable("No GEMINI_API_KEY in .env")
    return sorted(m.name.replace("models/", "") for m in _get_client().models.list())


def _parse_json(text):
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    return json.loads(text)


def _cost(tier, in_t, out_t):
    pi, po = os.getenv(f"PRICE_{tier.upper()}_IN"), os.getenv(f"PRICE_{tier.upper()}_OUT")
    if pi and po:
        return (in_t * float(pi) + out_t * float(po)) / 1_000_000
    return None


def _price(tier):
    try:
        return float(os.getenv(f"PRICE_{tier.upper()}_IN")), float(os.getenv(f"PRICE_{tier.upper()}_OUT"))
    except (TypeError, ValueError):
        return _PRICES[tier]


def spent_today():
    """USD spent on Gemini since midnight (server clock), from the usage table at the .env prices. Cached tokens count as
    normal ones (a little high, never low). A model that is not one of the three tiers counts at the strong price."""
    tier_of = {m: t for t, m in models().items()}
    total = 0.0
    for model, in_t, out_t in db.usage_since(time.strftime("%Y-%m-%d 00:00:00")):
        pi, po = _price(tier_of.get(model, "strong"))
        total += ((in_t or 0) * pi + (out_t or 0) * po) / 1_000_000
    return total


def _limit_message(cap, spent):
    return (f"The daily Gemini limit of ${cap:.2f} is reached (${spent:.2f} spent today). Drafting works again "
            "tomorrow, or an admin can raise DAILY_LIMIT_USD in .env.")


def _reserve(tier):
    """Hold this call's usual cost while it runs (so calls running side by side cannot all slip under the cap)."""
    global _inflight
    cap = daily_limit()
    with _budget_lock:
        if cap is not None:
            spent = spent_today()
            if spent + _inflight + _ALLOW[tier] > cap:
                raise DailyLimit(_limit_message(cap, spent))
        _inflight += _ALLOW[tier]


def _release(tier):
    global _inflight
    with _budget_lock:
        _inflight = max(0.0, _inflight - _ALLOW[tier])


def check_budget(tier="mid"):
    """DailyLimit when a call of this tier could not start now. Used before a long run, so it fails at once and plainly."""
    cap = daily_limit()
    if cap is not None and is_live():
        spent = spent_today()
        if spent + _inflight + _ALLOW[tier] > cap:
            raise DailyLimit(_limit_message(cap, spent))


def budget_text():
    """'$1.20 of $5.00 today' for the screen, '' when the cap is off or nothing can be spent (no key / mock)."""
    cap = daily_limit()
    return f"${spent_today():.2f} of ${cap:.2f} today" if cap is not None and is_live() else ""


def call(step, prompt, *, system=None, schema=None, files=None, case_id=None, mock=None,
         tier=None, temperature=0.2):
    files = files or []
    tier = tier or pick_tier(step, len(prompt), len(files))
    if not is_live():
        if mock is None:
            raise LLMUnavailable("No GEMINI_API_KEY in .env (or LLM_MOCK=1) and no mock for step " + step)
        db.usage_add(case_id, step, "mock", 0, 0)
        return mock() if callable(mock) else mock

    files = shrink.fit(files)  # scale down big photos, compress scans if too big; FileTooBig before any paid call
    _reserve(tier)
    try:
        return _call_live(step, prompt, system, schema, files, case_id, tier, temperature)
    finally:
        _release(tier)


def _call_live(step, prompt, system, schema, files, case_id, tier, temperature):
    from google.genai import types
    model = models()[tier]
    parts = [types.Part.from_bytes(data=b, mime_type=m) for b, m in files] + [prompt]
    cfg = {"temperature": temperature}
    if system:
        cfg["system_instruction"] = system
    if schema is not None:
        cfg["response_mime_type"] = "application/json"
        cfg["response_json_schema"] = schema
    # Thinking costs output tokens. Off/low for cheap and mid, model default for strong.
    if model.startswith("gemini-2.5"):  # old models use a token budget
        budget = {"cheap": 0, "mid": 512, "strong": -1}[tier]
        cfg["thinking_config"] = types.ThinkingConfig(thinking_budget=budget)
    elif tier != "strong":  # gemini 3.x / 4 use levels (3.5-flash-lite: MINIMAL ok; 3.8-flash needs LOW or higher)
        cfg["thinking_config"] = types.ThinkingConfig(thinking_level={"cheap": "MINIMAL", "mid": "LOW"}[tier])
    config = types.GenerateContentConfig(**cfg)

    last = None
    for attempt in range(3):
        try:
            resp = _get_client().models.generate_content(model=model, contents=parts, config=config)
            um = resp.usage_metadata
            in_t = (um.prompt_token_count or 0) if um else 0
            out_t = ((um.candidates_token_count or 0) + (um.thoughts_token_count or 0)) if um else 0
            db.usage_add(case_id, step, model, in_t, out_t, (um.cached_content_token_count or 0) if um else 0)
            return _parse_json(resp.text) if schema is not None else (resp.text or "")
        except (json.JSONDecodeError, KeyError) as e:  # bad JSON: retry once more with a nudge
            last = e
            parts = parts[:-1] + [prompt + "\n\nReturn ONLY valid JSON that matches the schema."]
        except Exception as e:  # rate limit / overload: back off
            last = e
            msg = str(e)
            if "thinking level" in msg.lower() and cfg.pop("thinking_config", None):  # model rejects the level
                config = types.GenerateContentConfig(**cfg)
                continue
            if "404" in msg or "not found" in msg.lower():
                raise LLMUnavailable(f"Model '{model}' not available for this key. Use 'Check models' on Home "
                                     f"and set GEMINI_MODEL_{tier.upper()} in .env. ({msg[:120]})")
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"LLM call failed for step {step}: {last}")


def usage_text(case_id=None):
    rows = db.usage_summary(case_id)
    in_t = sum(r["in_t"] or 0 for r in rows)
    out_t = sum(r["out_t"] or 0 for r in rows)
    cached = sum(r["cached_t"] or 0 for r in rows)
    calls = sum(r["calls"] for r in rows)
    return f"{calls} calls, {in_t:,} in ({cached:,} cached) / {out_t:,} out tokens"
